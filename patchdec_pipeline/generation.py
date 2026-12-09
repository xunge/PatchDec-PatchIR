"""Isolated, resumable batches of local Git projects, fixed to LLVM 18."""
import argparse
import concurrent.futures as cf
import copy
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import time
import threading
from contextlib import contextmanager

from .common import digest, file_sha, write_json
from .progress import emit, ProgressReader

ROOT=Path(__file__).resolve().parents[1]


def partition(names, size):
    if size<1:raise ValueError('batch size must be positive')
    names=sorted(names)
    return [names[i:i+size] for i in range(0,len(names),size)]


def batch_config(base, names, refs, tools, inner_jobs):
    cfg=copy.deepcopy(base)
    cfg['projects']=[{**p,'ref':refs[p['name']]} for p in cfg['projects'] if p['name'] in names]
    cfg['toolchain']={**cfg['toolchain'],**tools,'major':18,'backend':'llc','readelf':'readelf'}
    cfg['build'].update(inner_jobs=inner_jobs,keep_units=True)
    cfg['patchir']={'command':[]}
    return cfg


def atomic_json(path, value):
    path=Path(path); tmp=path.with_name(path.name+'.tmp')
    write_json(tmp,value); os.replace(tmp,path)


def validate_build_code_change(root, old, spec):
    """Explicitly adopt code only before any downstream artifacts have been made.

    Existing compilation caches remain keyed by their original compiler/config
    fingerprints. Later capture and normalization audits still validate them.
    This is an acknowledged code transition, not proof that the code is identical.
    """
    differences={k for k in old.keys() | spec.keys() if old.get(k)!=spec.get(k)}
    if differences!={'code_sha256'} or not spec.get('options',{}).get('llvm_only'):
        raise ValueError('build-code resume requires LLVM-only mode and ONLY code_sha256 to differ; changed: '+', '.join(sorted(differences)))
    root=Path(root)
    # Stage outputs live directly in the batch/attempt roots; never traverse
    # millions of compiler caches or Git worktrees just to check stage names.
    directories=[root,*root.glob('attempt-*'),*root.glob('batch-*'),*root.glob('batch-*/attempt-*')]
    for directory in directories:
        for pattern in ('normalization.sqlite*','normalize.done.json','normalized',
                        'raw','export-raw.done.json','global.sqlite*','patchir.sqlite*'):
            if next(directory.glob(pattern),None) is not None:
                raise ValueError('build-code resume is limited to compile-commits/assemble-variants; downstream artifacts exist: '+str(directory/pattern))
    for marker in Path(root).glob('batch-*/setup.done.json'):
        if not stage_valid(marker.parent,'setup'):
            raise ValueError('build-code resume rejected damaged setup: '+str(marker.parent))


def check_identity(root, spec, resume, allow_build_code_change=False):
    root=Path(root);path=root/'run.json'
    if path.exists():
        if not resume:raise FileExistsError('run exists; add --resume: '+str(root))
        old=json.loads(path.read_text())
        if old!=spec:
            if not allow_build_code_change:
                changed=', '.join(sorted(k for k in old.keys() | spec.keys() if old.get(k)!=spec.get(k)))
                raise ValueError('run configuration, refs, tools or code changed ('+changed+'); use a new work-root')
            validate_build_code_change(root,old,spec)
            history_path=root/'code-resume-history.json'
            history=json.loads(history_path.read_text()) if history_path.exists() else []
            history.append({'previous_spec':old,'new_code_sha256':spec['code_sha256'],
                            'time':time.time(),'scope':'explicit code adoption before downstream stages'})
            atomic_json(history_path,history)
            atomic_json(path,spec)
    else:
        if resume:raise FileNotFoundError('resume run.json missing: '+str(root))
        atomic_json(path,spec)


def save_stage(root, stage, outputs):
    files={str(Path(p).resolve()):file_sha(p) for p in outputs}
    atomic_json(Path(root)/(stage+'.done.json'),{'files':files})


def stage_valid(root, stage):
    path=Path(root)/(stage+'.done.json')
    if not path.exists():return False
    try:
        return all(Path(p).is_file() and file_sha(p)==h for p,h in json.loads(path.read_text())['files'].items())
    except (OSError,ValueError,KeyError):return False


def terminate_process_tree(pid):
    """Stop only this Linux process and its descendants, including new sessions.

    Freeze parents before walking children so a build script cannot fork out of
    the snapshot. Killing descendants first also covers util.run's setsid tools.
    """
    if pid<=1 or pid==os.getpid():raise ValueError('invalid cancellation process')
    stopped={}
    def freeze(target):
        try:
            stat=Path(f'/proc/{target}/stat').read_text().rsplit(') ',1)[1].split()
            os.kill(target,signal.SIGSTOP);stopped[target]=stat[19]
        except (FileNotFoundError,ProcessLookupError):pass
    freeze(pid)
    if pid not in stopped:return
    while True:
        added=False
        for path in Path('/proc').glob('[0-9]*/stat'):
            try:
                fields=path.read_text().rsplit(') ',1)[1].split();child=int(path.parent.name)
                if int(fields[1]) in stopped and child not in stopped:
                    freeze(child);added=True
            except (FileNotFoundError,ProcessLookupError):pass
        if not added:break
    for target,start in reversed(list(stopped.items())):
        try:
            current=Path(f'/proc/{target}/stat').read_text().rsplit(') ',1)[1].split()[19]
            if current==start:os.kill(target,signal.SIGKILL)
        except (FileNotFoundError,ProcessLookupError):pass


def run_stage(root, stage, command, cwd, env, outputs, resume=False):
    root=Path(root)
    if resume and (root/(stage+'.done.json')).exists():
        if stage_valid(root,stage):return
        raise ValueError(f'completed {stage} outputs damaged or missing; use a new work-root: {root}')
    # A stale success marker must not survive a failed rerun.
    (root/(stage+'.done.json')).unlink(missing_ok=True)
    with (root/(stage+'.log')).open('a',encoding='utf-8') as log:
        log.write('\nCOMMAND '+json.dumps(list(map(str,command)))+'\n');log.flush()
        process=subprocess.Popen(list(map(str,command)),cwd=cwd,env=env,stdout=log,stderr=subprocess.STDOUT)
        try:
            rc=process.wait()
        except BaseException:
            terminate_process_tree(process.pid);process.wait()
            raise
    if rc:raise RuntimeError(f'{stage} failed (exit {rc}); see {root / (stage+".log")}')
    save_stage(root,stage,outputs)


def _command(argv, env=None, timeout=120):
    return subprocess.check_output(list(map(str,argv)),env=env,text=True,stderr=subprocess.STDOUT,timeout=timeout).strip()


def preflight(a):
    import yaml
    pd=Path(a.patchdec_root).resolve(); repos=Path(a.git_root).resolve()
    if not (pd/'patchdec/cli.py').is_file():raise ValueError('missing PatchDec builder: '+str(pd))
    base=yaml.safe_load(Path(a.base_config).read_text())
    known={p['name']:p for p in base['projects']}
    if len(known)!=len(base['projects']):raise ValueError('duplicate configured project names')
    names=sorted(p.name for p in repos.iterdir() if p.is_dir()) if not a.projects else sorted(a.projects.split(','))
    if not names or len(set(names))!=len(names):raise ValueError('no projects or duplicate selection')
    if set(names)-known.keys():raise ValueError('missing project profiles: '+','.join(sorted(set(names)-known.keys())))
    for name in names:
        if not re.fullmatch(r'[A-Za-z0-9_.-]+',name) or name in ('.','..'):raise ValueError('invalid project name')
        if not (repos/name).is_dir():raise FileNotFoundError(repos/name)
    errors=[]; tools={}; versions={}
    for key in ('clang','llc','objdump','clang_format','opt'):
        executable=shutil.which(getattr(a,key))
        if not executable:errors.append('missing '+getattr(a,key));continue
        version=_command([executable,'--version'])
        if not re.search(r'\bversion\s+18\.',version,re.I):errors.append(key+' must be version 18: '+version.splitlines()[0])
        tools[key]=str(Path(executable).absolute());versions[key]=version
    if 'clang' in tools:
        cxx=Path(tools['clang']).with_name(Path(tools['clang']).name.replace('clang','clang++',1))
        if not cxx.is_file():cxx=Path(tools['clang']).with_name('clang++')
        if not cxx.is_file():errors.append('matching clang++ missing: '+str(cxx))
        else:
            versions['cxx']=_command([cxx,'--version'])
            if not re.search(r'\bversion\s+18\.',versions['cxx'],re.I):errors.append('clang++ must be version 18')
            tools['cxx']=str(cxx)
    for tool in ('git','readelf','diff','cmake','make','cc','pkg-config'):
        if not shutil.which(tool):errors.append('missing '+tool)
    if any(known[n].get('build',{}).get('kind','auto') in ('bear','auto') for n in names) and not shutil.which('bear'):
        errors.append('missing bear (required by selected project profiles)')
    env=os.environ.copy();env['PYTHONPATH']=os.pathsep.join([str(ROOT),str(pd),env.get('PYTHONPATH','')])
    try:
        versions['python']=_command([a.python,'-c','import sys,yaml,tree_sitter,tree_sitter_c,rich;print(sys.version)'],env)
        versions['python_packages']=json.loads(_command([a.python,'-c',
            'import json,importlib.metadata as m;print(json.dumps({k:m.version(k) for k in ("PyYAML","tree-sitter","tree-sitter-c")}))'],env))
    except (OSError,subprocess.CalledProcessError) as e:
        errors.append('Python needs PyYAML, tree-sitter, tree-sitter-c and Rich: '+str(e))
    if not Path(a.libclang).is_file():errors.append('missing libclang: '+a.libclang)
    else:
        sys.path.insert(0,str(ROOT/'scripts/patchdec_v323'))
        try:
            import semantic32
            versions['libclang']=semantic32.api(a.libclang,18).version
        except (RuntimeError,OSError) as e:errors.append(str(e))
    if getattr(a,'llvm_only',False):pass
    elif not Path(a.plugin).is_file():errors.append('missing plugin: '+a.plugin)
    elif 'opt' in tools:
        try:
            subprocess.run([tools['opt'],'-load-pass-plugin',str(Path(a.plugin).resolve()),'-passes=verify','-disable-output','-'],
                           input='define i32 @probe() { ret i32 0 }\n',text=True,capture_output=True,check=True,timeout=30)
        except (subprocess.SubprocessError,OSError) as e:errors.append('cannot load LLVM18 plugin: '+str(e))
    if errors:raise ValueError('preflight failed:\n  '+'\n  '.join(errors))
    refs={n:_command(['git','-C',repos/n,'rev-parse','--verify',known[n].get('ref','HEAD')+'^{commit}']) for n in names}
    # Hash both implementation trees and the scripts that define this run.
    code=[]
    for folder in (ROOT/'patchir',ROOT/'patchdec_pipeline',ROOT/'patchdec_assembly',ROOT/'scripts/patchdec_v323',pd/'patchdec'):
        code.extend((str(p),file_sha(p)) for p in sorted(folder.glob('*.py')))
    # Concurrency and progress may change on resume; all content-affecting options are frozen.
    options={k:v for k,v in vars(a).items() if k not in ('resume','dry_run','progress','batch_processes','build_jobs','normalize_jobs','patchir_jobs','global_build_jobs','global_normalize_jobs','global_patchir_jobs','retry_failed','out','attempt','previous_attempt','resume_build_code_change')}
    spec={'version':'clang18-batched-v2','options':options,'projects':names,'refs':refs,
          'batches':partition(names,a.batch_size),'base_config_sha256':file_sha(a.base_config),
          'code_sha256':digest(code),'plugin_sha256':None if getattr(a,'llvm_only',False) else file_sha(a.plugin),
          'libclang_sha256':file_sha(a.libclang),'tools':tools,'versions':versions,
          'tool_sha256':{k:file_sha(v) for k,v in tools.items()}}
    return base,spec,env


def _jsonl_outputs(directory):
    return [directory/n for n in ('manifest.json','train.jsonl','validation.jsonl','test.jsonl')]


def batch_worker(job):
    # New process group lets the parent terminate the entire batch on interruption.
    if os.getsid(0)!=os.getpid():os.setsid()
    signal.signal(signal.SIGTERM,lambda *_:sys.exit(143))
    a,base,spec,env,index,names=job
    d=Path(a.work_root)/f'batch-{index:02d}';d.mkdir(exist_ok=True)
    artifacts=d/getattr(a,'attempt','.')
    artifacts.mkdir(parents=True,exist_ok=True)
    atomic_json(d/'worker.json',{'pid':os.getpid(),'start':Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19]})
    env=env.copy();env['PATCHDEC_PROGRESS_FILE']=str(d/'events.jsonl')
    env['PATCHDEC_STRICT_BATCH']='1'
    resume=a.resume; py=a.python; pd=Path(a.patchdec_root).resolve()
    vend=ROOT/'scripts/patchdec_v323'; ws=d/'workspace';config=d/'config.yaml'
    def run(stage,cmd,outputs):
        emit_path=os.environ.get('PATCHDEC_PROGRESS_FILE')
        os.environ['PATCHDEC_PROGRESS_FILE']=env['PATCHDEC_PROGRESS_FILE']
        try:emit(stage,0,0)
        finally:
            if emit_path is None:os.environ.pop('PATCHDEC_PROGRESS_FILE',None)
            else:os.environ['PATCHDEC_PROGRESS_FILE']=emit_path
        run_stage(d if stage in ('setup','mine') else artifacts,stage,cmd,pd,env,outputs,resume)
    try:
        if not stage_valid(d,'setup'):
            # setup cannot be replayed onto a partially-created workspace.
            if ws.exists() or config.exists():
                raise ValueError('incomplete setup; use a new work-root or remove only this incomplete batch directory: '+str(d))
            import yaml
            cfg=batch_config(base,names,spec['refs'],{k:spec['tools'][k] for k in ('clang','llc','objdump')},a.inner_jobs)
            cfg['build'].update(assembly_format=a.assembly_format,assembly_data_mode=a.assembly_data_mode)
            seed=d/'base.yaml';seed.write_text(yaml.safe_dump(cfg,sort_keys=False))
            run('setup',[py,vend/'patchdec_context_v31.py','setup','--config',seed,'--git-root',a.git_root,
                         '--root',ws,'--out-config',config,'--real-clang',spec['tools']['clang']],
                [config,ws/'clang-context-v31',ws/'bin/clang-18',ws/'bin/clang++-18'])
        if not (ws/'git-histories').is_symlink():raise ValueError('batch Git history link missing')
        prefix=[py,'-m','patchdec','--config',config,'--root',ws]
        selection=['--projects',','.join(names)]
        # Mutable DB is not fingerprinted at mining time; build extends it.
        if stage_valid(d,'mine') and not (ws/'state.db').is_file():raise ValueError('completed mining database missing')
        run('mine',prefix+['mine',*selection,'--limit-commits',str(a.limit_commits)],[])
        run('build',prefix+['build',*selection,'--opts',a.opts,'--jobs',str(a.build_jobs),'--allow-build-scripts','--limit-pairs',str(a.limit_pairs),*(['--retry-failed'] if a.retry_failed else [])],[ws/'state.db'])
        run('failure-report',prefix+['failures',*selection,'--out',artifacts/'failures.jsonl'],[artifacts/'failures.jsonl'])
        raw=artifacts/'raw'; norm=artifacts/'normalized';store=ws/'cache/contexts_v31';cache=artifacts/'normalization.sqlite'
        run('export-raw',prefix+['export',*selection,'--opts',a.opts,'--out',raw],_jsonl_outputs(raw))
        run('audit-raw',[py,vend/'patchdec_context_v31.py','audit','--inputs',raw,'--store',store,'--deep','--report',artifacts/'capture-report.json'],[artifacts/'capture-report.json'])
        stats=[py,vend/'filter_normalize_patchdec_v3_2_3.py','stats','--inputs',raw,'--context-store',store,
               '--cache',cache,'--clang',spec['tools']['clang'],'--clang-format',spec['tools']['clang_format'],
               '--libclang',a.libclang,'--objdump',spec['tools']['objdump'],'--jobs',str(a.normalize_jobs),
               '--allow-stdlib','--verify-ir','--symbol-mode','variant-local','--assembly-mode','function-only','--assembly-format',a.assembly_format,'--assembly-data-mode',a.assembly_data_mode,'--source-diff-mode',a.source_diff_mode]
        if resume and not stage_valid(artifacts,'normalize') and (cache.exists() or Path(str(cache)+'.tmp').exists()):stats+=['--resume']
        previous=d/getattr(a,'previous_attempt','.')/'normalization.sqlite'
        if a.retry_failed and previous.is_file():stats+=['--reuse-cache',str(previous),'--retry-rejected']
        run('normalize',stats,[cache,Path(str(cache)+'.report.json')])
        run('export-normalized',[py,vend/'filter_normalize_patchdec_v3_2_3.py','export','--cache',cache,'--require-units','--out',norm],_jsonl_outputs(norm))
        if getattr(a,'llvm_only',False):
            os.environ['PATCHDEC_PROGRESS_FILE']=env['PATCHDEC_PROGRESS_FILE'];emit('done',1,1)
            return {'index':index,'input':str(norm)}
        pir=artifacts/'patchir.sqlite'
        cmd=[py,'-m','patchdec_pipeline','build','--inputs',norm,'--cache',pir,'--unit-root',pd,
             '--plugin',a.plugin,'--opt',spec['tools']['opt'],'--view',a.view,'--patchir-profile',a.patchir_profile,'--jobs',str(a.patchir_jobs),
             '--timeout',str(a.timeout),'--max-module-mb',str(a.max_module_mb),'--scratch',Path(a.work_root)/'scratch']
        if resume and pir.exists() and not stage_valid(artifacts,'patchir'):cmd+=['--resume']
        run('patchir',cmd,[pir,Path(str(pir)+'.report.json')])
        os.environ['PATCHDEC_PROGRESS_FILE']=env['PATCHDEC_PROGRESS_FILE'];emit('done',1,1)
        return {'index':index,'input':str(norm),'cache':str(pir)}
    except BaseException as e:
        os.environ['PATCHDEC_PROGRESS_FILE']=env['PATCHDEC_PROGRESS_FILE'];emit('failed',0,1,error=str(e))
        raise
    finally:
        (d/'worker.json').unlink(missing_ok=True)


def render(reader, paths, finished, total, interactive):
    from rich.console import Console
    from .progress import progress_table
    Console(stderr=True).print(progress_table(reader, paths, finished, total))


def _stop_batches(work_root):
    for p in Path(work_root).glob('batch-*/worker.json'):
        try:
            info=json.loads(p.read_text());pid=info['pid']
            start=Path(f'/proc/{pid}/stat').read_text().rsplit(') ',1)[1].split()[19]
            if start==info['start'] and os.getsid(pid)==pid:terminate_process_tree(pid)
        except (ProcessLookupError,FileNotFoundError):pass


@contextmanager
def final_progress(work, enabled):
    path=work/'global-events.jsonl';previous=os.environ.get('PATCHDEC_PROGRESS_FILE')
    os.environ['PATCHDEC_PROGRESS_FILE']=str(path)
    stop=threading.Event();reader=ProgressReader()
    def monitor():
        last=0
        while not stop.wait(1):
            if sys.stderr.isatty() or time.monotonic()-last>=15:
                render(reader,[path],0,1,sys.stderr.isatty());last=time.monotonic()
    thread=threading.Thread(target=monitor,daemon=True) if enabled else None
    if thread:thread.start()
    success=False
    try:
        yield
        success=True
    finally:
        stop.set()
        if thread:
            thread.join();render(reader,[path],int(success),1,sys.stderr.isatty())
        if previous is None:os.environ.pop('PATCHDEC_PROGRESS_FILE',None)
        else:os.environ['PATCHDEC_PROGRESS_FILE']=previous


def generate(a):
    base,spec,env=preflight(a)
    work=Path(a.work_root).resolve(); out=Path(a.out).resolve()
    if work==out or work in out.parents or out in work.parents:raise ValueError('work-root and out must be separate directories')
    if a.dry_run:
        print(json.dumps(spec,ensure_ascii=False,indent=2));return 0
    if out.exists() and a.retry_failed:raise ValueError('published output is immutable; use --out with a new directory for retry')
    if out.exists():
        if not a.resume:raise FileExistsError(out)
        if not (work/'run.json').is_file() or json.loads((work/'run.json').read_text())!=spec:
            raise ValueError('existing output does not match run identity')
        if json.loads((out/'manifest.json').read_text()).get('provenance',{}).get('run_sha256')!=digest(spec):
            raise ValueError('existing output does not match run identity')
        if getattr(a,'llvm_only',False):
            from .llvm_dataset import audit_llvm
            checked=audit_llvm(out,spec['tools']['opt'],a.timeout)
        elif a.patchir_profile=='lite':
            from .project_dataset import audit_projected_dataset
            checked=audit_projected_dataset(out,out.with_name(out.name+'.full'))
        else:
            from .minimal import audit_minimal
            checked=audit_minimal(out)
        if checked['issues']:raise ValueError('existing output failed audit: '+str(checked['issues']))
        print('Dataset already complete: '+str(out));return 0
    work.mkdir(parents=True,exist_ok=True)
    with (work/'run.lock').open('a') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise RuntimeError('another generator is using this work-root')
        check_identity(work,spec,a.resume,getattr(a,'resume_build_code_change',False))
        attempt_file=work/'attempt.json'
        previous=json.loads(attempt_file.read_text())['path'] if attempt_file.exists() else '.'
        a.previous_attempt=previous
        if a.retry_failed:
            number=1
            while (work/f'attempt-{number:03d}').exists():number+=1
            a.attempt=f'attempt-{number:03d}'
            (work/a.attempt).mkdir()
            atomic_json(attempt_file,{'path':a.attempt})
        else:a.attempt=previous
        (work/'scratch').mkdir(exist_ok=True)
        env['PATCHDEC_RESOURCE_ROOT']=str(work/'resources')
        for stage,key in [('COMPILE','global_build_jobs'),('NORMALIZE','global_normalize_jobs'),('PATCHIR','global_patchir_jobs')]:
            env['PATCHDEC_LIMIT_'+stage]=str(getattr(a,key))
        batches=spec['batches'];reader=ProgressReader();results=[];errors=[]
        paths=[work/f'batch-{i:02d}'/'events.jsonl' for i in range(1,len(batches)+1)]
        import multiprocessing
        pool=cf.ProcessPoolExecutor(max_workers=min(a.batch_processes,len(batches)),mp_context=multiprocessing.get_context('spawn'))
        futures={}
        from rich.live import Live
        from rich.console import Console
        from .progress import progress_table
        live=Live(progress_table(reader,paths,0,len(batches)),console=Console(stderr=True),refresh_per_second=4) if a.progress and sys.stderr.isatty() else None
        if live:live.start()
        try:
            futures={pool.submit(batch_worker,(a,base,spec,env,i,names)):i for i,names in enumerate(batches,1)}
            pending=set(futures)
            while pending:
                done,pending=cf.wait(pending,timeout=1,return_when=cf.FIRST_COMPLETED)
                for f in done:
                    try:results.append(f.result())
                    except Exception as e:errors.append(f'batch-{futures[f]:02d}: {e}')
                if live:live.update(progress_table(reader,paths,len(results)+len(errors),len(batches)))
                elif a.progress and (done or int(time.monotonic())%15==0):
                    render(reader,paths,len(results)+len(errors),len(batches),False)
            if errors:raise RuntimeError('batches failed; no dataset published:\n'+'\n'.join(errors))
        except BaseException:
            for f in futures:f.cancel()
            _stop_batches(work)
            # Also cover a worker interrupted before it could write worker.json.
            for process in list((getattr(pool,'_processes',None) or {}).values()):
                if process.is_alive():terminate_process_tree(process.pid)
            raise
        finally:
            if live:live.stop()
            pool.shutdown(wait=True,cancel_futures=True)
        from .merge import merge_caches
        from .minimal import publish_minimal
        results.sort(key=lambda r:r['index']);global_cache=work/getattr(a,'attempt','.')/'global.sqlite'
        # Checkpoint the final phase too: never reuse results from changed batch caches.
        if a.progress:print('All batches finished; applying global conflict checks and exporting...',flush=True)
        with final_progress(work,a.progress):
            if getattr(a,'llvm_only',False):
                from .store import create, discard_empty_index
                resume_index=a.resume and global_cache.exists()
                if resume_index and discard_empty_index(global_cache):resume_index=False
                db=create(global_cache,[r['input'] for r in results],{'profile':'full-llvm-v1'},resume=resume_index)
            else:
                db=merge_caches(global_cache,[r['input'] for r in results],[r['cache'] for r in results],resume=a.resume and global_cache.exists())
            try:
                provenance={'run_sha256':digest(spec),'run_file':str(work/'run.json'),
                            'versions':spec['versions'],'refs':spec['refs']}
                history=work/'code-resume-history.json'
                if history.exists():provenance['code_resume_history']=json.loads(history.read_text())
                if getattr(a,'llvm_only',False):
                    from .llvm_dataset import publish_llvm
                    manifest=publish_llvm(db,out,a.patchdec_root,spec['tools']['opt'],a.timeout,provenance)
                else:
                    provenance['view']=a.view
                    manifest=publish_minimal(db,out,provenance)
                    from .reporting import workflow_report
                    workflow_report(work,results,db,manifest)
            finally:db.close()
        print(json.dumps({'output':str(out),'variants':manifest['variants'],'rejected':manifest.get('rejected',{}),'projection_failures':manifest.get('projection_failures',0)},ensure_ascii=False,indent=2))
    return 0


def parser(llvm_only=False):
    p=argparse.ArgumentParser(description='Generate source/ASM pairs with complete original LLVM18 modules.' if llvm_only else __doc__)
    for name in ('patchdec-root','git-root','base-config','work-root','out'):p.add_argument('--'+name,required=True)
    p.add_argument('--python',default=sys.executable)
    p.add_argument('--projects',help='optional comma-separated subset; default all local directories')
    for name,default in [('batch-size',5),('batch-processes',9),('build-jobs',1),('inner-jobs',1),('normalize-jobs',1),('patchir-jobs',1),('timeout',300),('max-module-mb',64),('global-build-jobs',9),('global-normalize-jobs',9),('global-patchir-jobs',9)]:
        if llvm_only and name in ('patchir-jobs','global-patchir-jobs','max-module-mb'):
            p.set_defaults(**{name.replace('-','_'):default})
        else:p.add_argument('--'+name,type=int,default=default)
    p.add_argument('--opts',default='0,1,2,3')
    p.add_argument('--limit-commits',type=int,default=0,help='new commits per project; 0 unlimited')
    p.add_argument('--limit-pairs',type=int,default=0,help='build pairs per batch; 0 unlimited')
    p.add_argument('--retry-failed',action='store_true',help='with --resume, create a new downstream attempt and retry failed builds')
    p.add_argument('--source-diff-mode',choices=('ast','line'),default='ast')
    p.add_argument('--assembly-format',choices=('compact','addressed'),default='compact')
    p.add_argument('--assembly-data-mode',choices=('none','referenced-constants'),default='referenced-constants')
    for name,default in [('clang','clang-18'),('llc','llc-18'),('objdump','llvm-objdump-18'),('clang-format','clang-format-18'),('opt','opt-18'),('libclang','/usr/lib/llvm-18/lib/libclang.so.1'),('plugin',str(ROOT/'build/PatchIR.so'))]:
        if llvm_only and name=='plugin':p.set_defaults(plugin=None)
        else:p.add_argument('--'+name,default=default)
    if llvm_only:p.set_defaults(view=None,patchir_profile='full')
    else:
        p.add_argument('--view',choices=('model','native'),default='model')
        p.add_argument('--patchir-profile',choices=('full','lite'),default='full')
    p.add_argument('--assembly-mode',choices=('function-only',),default='function-only')
    if llvm_only:p.set_defaults(export_profile='full-llvm',cohort='source-asm',llvm_only=True)
    else:
        p.add_argument('--export-profile',choices=('training-minimal',),default='training-minimal')
        p.add_argument('--cohort',choices=('common',),default='common')
    p.add_argument('--progress',action=argparse.BooleanOptionalAction,default=True)
    if llvm_only:
        p.add_argument('--resume-build-code-change',action='store_true',
                       help='explicitly accept a code-only change before downstream stages, retaining old identity in history')
    p.add_argument('--resume',action='store_true');p.add_argument('--dry-run',action='store_true',help='read-only preflight and frozen plan; do not create workspaces')
    return p


def main(argv=None, llvm_only=False):
    p=parser(llvm_only);a=p.parse_args(argv)
    if a.patchir_profile=='lite' and a.view!='model':p.error('PatchIR-Lite requires --view model')
    for key in ('batch_size','batch_processes','build_jobs','inner_jobs','normalize_jobs','patchir_jobs','timeout','max_module_mb','global_build_jobs','global_normalize_jobs','global_patchir_jobs'):
        if getattr(a,key)<1:p.error(key+' must be positive')
    if a.limit_commits<0 or a.limit_pairs<0:p.error('sample limits must be nonnegative')
    if a.retry_failed and not a.resume:p.error('--retry-failed requires --resume')
    if getattr(a,'resume_build_code_change',False) and not a.resume:p.error('--resume-build-code-change requires --resume')
    if not a.opts or any(x not in ('0','1','2','3') for x in a.opts.split(',')) or len(set(a.opts.split(',')))!=len(a.opts.split(',')):
        p.error('--opts must be unique comma-separated levels 0,1,2,3')
    # Normalize paths before freezing identity and starting spawn workers.
    for key in ('patchdec_root','git_root','base_config','work_root','out','plugin','libclang'):
        if getattr(a,key) is not None:setattr(a,key,str(Path(getattr(a,key)).resolve()))
    try:return generate(a)
    except (ValueError,RuntimeError,OSError,subprocess.SubprocessError) as e:
        print(str(e),file=sys.stderr);return 1
    except KeyboardInterrupt:
        print('Interrupted; rerun with --resume.',file=sys.stderr);return 130
