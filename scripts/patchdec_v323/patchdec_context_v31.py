#!/usr/bin/env python3
"""PatchDec v3.1: capture compiler context during real LLVM IR compilation.
Only explicitly configured trusted local builder commands are intercepted.
No project files or existing builder databases are edited by setup/audit.
"""
from __future__ import annotations
import argparse, collections, gzip, hashlib, json, os, re, shlex, shutil, subprocess, sys, tempfile
from pathlib import Path
from functools import lru_cache
SCHEMA='patchdec-context-v3.1'

def sha(b): return hashlib.sha256(b).hexdigest()
def canonical(x): return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def file_sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()
@lru_cache(maxsize=8192)
def _cached_sha(p,size,mtime,ctime): return file_sha(p)
def stable_file_sha(p):
    p=Path(p).resolve(); st=p.stat(); return _cached_sha(str(p),st.st_size,st.st_mtime_ns,st.st_ctime_ns)
def absolute(p,cwd): return os.path.abspath(os.path.join(cwd,p))
def command_id(argv,cwd): return sha(canonical([absolute(cwd,'.'),list(argv)]))
def atomic(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,name=tempfile.mkstemp(prefix='.tmp-',dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as f: f.write(data)
        os.replace(name,path)
    finally:
        if os.path.exists(name): os.unlink(name)
def blob_path(store,h):
    if not re.fullmatch('[0-9a-f]{64}',h): raise ValueError('invalid blob digest')
    return Path(store)/'blobs'/h[:2]/(h+'.gz')
def put(store,data):
    h=sha(data); p=blob_path(store,h)
    if not p.exists(): atomic(p,gzip.compress(data,compresslevel=3,mtime=0))
    return h
def get(store,h,max_bytes=256*1024*1024):
    with gzip.open(blob_path(store,h),'rb') as f: b=f.read(max_bytes+1)
    if len(b)>max_bytes or sha(b)!=h: raise ValueError('invalid or oversized context blob '+h)
    return b
def read_limited(p,limit):
    with open(p,'rb') as f: b=f.read(limit+1)
    if len(b)>limit: raise ValueError('capture exceeds size limit: '+str(p))
    return b

def split_frontend(argv,cwd):
    # Only the builder's single-C-file clang -S -emit-llvm -o file.ll path.
    flags=[]; sources=[]; output=None; lang=None; i=0
    takes={'-I','-isystem','-iquote','-idirafter','-include','-imacros','-D','-U','-target','--target','--sysroot','-isysroot','-resource-dir','-Xclang','-Xpreprocessor','-Xassembler','-B','-gcc-toolchain','--gcc-toolchain','-arch','-fdebug-prefix-map'}
    while i<len(argv):
        a=argv[i]; i+=1
        if a in ('-S','-c','-emit-llvm','-E','-P','-fsyntax-only','-MD','-MMD','-MP','-MG','-M','-MM'): continue
        if a in ('-o','-x','-MF','-MT','-MQ','-MJ') or a in takes:
            if i>=len(argv): raise ValueError('missing argument '+a)
            b=argv[i]; i+=1
            if a=='-o': output=absolute(b,cwd)
            elif a=='-x': lang=b
            elif a not in ('-MF','-MT','-MQ','-MJ'): flags.extend([a,b])
            continue
        if a.startswith(('-MF','-MT','-MQ','-MJ')) and len(a)>3: continue
        if a.startswith('@'): raise ValueError('response file unsupported in context capture')
        if not a.startswith('-'):
            if a.endswith('.c'): sources.append(absolute(a,cwd)); continue
            raise ValueError('unexpected frontend input '+a)
        flags.append(a)
    if len(sources)!=1 or lang not in (None,'c') or not output or not output.endswith('.ll'):
        raise ValueError('expected one C input and -o *.ll')
    return flags,sources[0],output

# -E with dependency output records actual included files, including system and generated headers.
def parse_deps(data,cwd):
    s=data.decode('utf-8','surrogateescape').replace('\\\n',' ')
    if not s.startswith('patchdec_unit:'): raise ValueError('unexpected dependency file')
    s=s.split(':',1)[1].replace('$$','$')
    # Clang Make escaping: backslash-space, backslash-#, and backslash-backslash.
    parts=re.findall(r'(?:\\.|[^\s\\])+',s)
    return sorted(set(absolute(re.sub(r'\\(.)',r'\1',x),cwd) for x in parts))

def run_checked(cmd,cwd,timeout):
    p=subprocess.run(cmd,cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout)
    if p.returncode: raise RuntimeError(p.stderr.decode('utf-8','replace')[-4000:] or f'compiler exit {p.returncode}')
    return p.stdout

def semantic_options(flags):
    # Strip preprocessing-only flags; preserve other original compiler flags for audit.
    # Offline parsing only replays V3-supported semantic flags; unsupported ones fail closed.
    out=[]; std='gnu17'; target=None; i=0
    pathopts=('-I','-isystem','-iquote','-idirafter','-include','-imacros','-D','-U','--sysroot','-isysroot','-resource-dir','-B','-gcc-toolchain','--gcc-toolchain')
    while i<len(flags):
        a=flags[i]; i+=1
        if a in pathopts: i+=1; continue
        if a in ('-target','--target'): target=flags[i]; i+=1; continue
        if a.startswith('--target='): target=a.split('=',1)[1]; continue
        if a.startswith('-std='): std=a.split('=',1)[1]; continue
        if a.startswith(('-I','-D','-U')) or any(a.startswith(k+'=') for k in pathopts): continue
        # Diagnostics only, not -Wa/-Wp/-Wl options.
        if a in ('-w','-W') or (a.startswith('-W') and not a.startswith(('-Wa,','-Wp,','-Wl,'))): continue
        if a=='-pipe': continue
        if a=='-ansi': std='c89'; continue
        out.append(a)
    return std,target,out

def capture(real,store,argv,timeout,limit):
    cwd=os.getcwd(); flags,src,out=split_frontend(argv,cwd); store=Path(store)
    # Avoid changing the existing build flags. Capture before real compilation; verify
    # all dependency bytes again afterwards. Preprocessing and compiling are separate passes.
    with tempfile.TemporaryDirectory(prefix='capture-',dir=store/'tmp') as td:
        td=Path(td); pp=td/'unit.i'; dep=td/'unit.d'; macros=td/'unit.macros.i'
        base=[real,*flags,'-x','c','-E']
        run_checked([*base,'-MD','-MF',str(dep),'-MT','patchdec_unit',src,'-o',str(pp)],cwd,timeout)
        pre=read_limited(pp,limit); paths=parse_deps(read_limited(dep,limit),cwd)
        if src not in paths: paths.append(src)
        files=[]; volatile=set()
        for p in sorted(set(paths)):
            b=read_limited(p,limit); files.append({'path':p,'sha256':put(store,b),'size':len(b)})
            volatile.update(x.decode() for x in re.findall(rb'\b__(?:DATE|TIME|TIMESTAMP)__\b',b))
        run_checked([*base,'-dD',src,'-o',str(macros)],cwd,timeout)
        macro_bytes=read_limited(macros,limit)
        # Actual build stays unchanged: original argv, cwd, environment, compiler.
        rc=subprocess.run([real,*argv],cwd=cwd).returncode
        if rc: return rc
        if not Path(out).is_file(): raise ValueError('real compiler did not produce '+out)
        for f in files:
            if file_sha(f['path'])!=f['sha256']: raise ValueError('dependency changed during capture: '+f['path'])
        std,target,sem=semantic_options(flags)
        if target is None: target=run_checked([real,'-dumpmachine'],cwd,timeout).decode().strip()
        version=run_checked([real,'--version'],cwd,timeout).decode().splitlines()[0]
        # Strip only line markers for stable byte-offset AST parsing; retain full marked unit.
        plain=re.sub(rb'(?m)^[ \t]*#[ \t]+\d+[ \t]+"(?:[^"\\]|\\.)*"[^\n]*$',b'',pre)
        # Capture time-dependent predefined macros are explicitly noted, not claimed exact.
        macro_index=b'\n'.join(x for x in macro_bytes.splitlines() if re.match(rb'^[ \t]*#[ \t]*(?:define|undef)\b',x))+b'\n'
        record={'schema':SCHEMA,'command_id':command_id(argv,cwd),'cwd':cwd,'argv':argv,'real_clang':real,'clang_version':version,'source_path':src,'output_path':out,'ir_sha256':file_sha(out),'source_sha256':next(x['sha256'] for x in files if x['path']==src),'preprocessed_sha256':put(store,pre),'plain_sha256':put(store,plain),'macro_trace_sha256':put(store,macro_bytes),'macro_index_sha256':put(store,macro_index),'dependencies':files,'std':std,'target':target,'semantic_flags':sem,'volatile_macro_tokens':sorted(set(volatile)),'preprocess_and_compile_separate_passes':True,'environment':{k:os.environ[k] for k in ('CPATH','C_INCLUDE_PATH','CPLUS_INCLUDE_PATH','LANG','LC_ALL','SOURCE_DATE_EPOCH','SDKROOT') if k in os.environ}}
        dest=store/'commands'/record['command_id'][:2]/(record['command_id']+'.json')
        # Do not overwrite inconsistent records, e.g. a mutable source under same path.
        if dest.exists():
            old=json.loads(dest.read_text())
            if old!=record: raise ValueError('capture command identity collision: '+str(dest))
        else: atomic(dest,canonical(record)+b'\n')
        return 0

def load_side(store,row,side,verify_ir=True):
    m=row.get('metadata') or {}; info=m.get(side+'_compile') or {}; argv=info.get('frontend'); cwd=info.get('cwd')
    if not isinstance(argv,list) or len(argv)<2 or not isinstance(cwd,str) or not cwd: raise ValueError('missing_frontend_metadata')
    key=command_id(argv[1:],cwd); p=Path(store)/'commands'/key[:2]/(key+'.json')
    if not p.is_file(): raise ValueError('missing_captured_command: '+key)
    rec=json.loads(p.read_text());
    if rec.get('schema')!=SCHEMA or rec.get('command_id')!=key or rec['argv']!=argv[1:] or rec['cwd']!=absolute(cwd,'.'): raise ValueError('capture_identity_mismatch')
    if verify_ir:
        path=m.get('module_ir_'+side)
        if not isinstance(path,str) or not Path(path).is_file(): raise ValueError('missing_module_ir_'+side)
        if stable_file_sha(path)!=rec['ir_sha256']: raise ValueError('capture_ir_hash_mismatch_'+side)
    return rec

def setup(a):
    import yaml
    base=Path(a.config).resolve(); root=Path(a.root).resolve(); store=Path(a.store).resolve() if a.store else root/'cache'/'contexts_v31'; out=Path(a.out_config).resolve()
    if root.exists() or out.exists() or store.exists(): raise FileExistsError('new root, context store and config must not exist')
    if not shutil.which(a.real_clang): raise RuntimeError('real clang not found')
    real=str(Path(shutil.which(a.real_clang)).resolve()); config=yaml.safe_load(base.read_text())
    if not isinstance(config.get('toolchain'),dict) or not isinstance(config.get('build'),dict): raise ValueError('unexpected builder config schema')
    repos=Path(a.git_root).resolve();
    if not repos.is_dir(): raise ValueError('missing local git root')
    root.mkdir(parents=True); store.mkdir(parents=True); (store/'tmp').mkdir(); (root/'git-histories').symlink_to(repos,target_is_directory=True)
    wrapper=root/'clang-context-v31'; script=Path(__file__).resolve()
    command=[sys.executable,str(script),'compiler','--real-clang',real,'--store',str(store),'--timeout',str(a.capture_timeout),'--max-mb',str(a.max_mb),'--']
    wrapper.write_text('#!/bin/sh\nexec '+shlex.join(command)+' "$@"\n'); wrapper.chmod(0o755)
    # Compiler basenames must be recognized by the builder's CDB sanitizer.
    # Keep the historical wrapper path as a compatible implementation detail.
    version=run_checked([real,'--version'],str(root),30).decode()
    major=re.search(r'clang version (\d+)',version)[1]
    bindir=root/'bin'; bindir.mkdir()
    frontend=bindir/('clang-'+major); frontend.symlink_to(wrapper)
    cxx=bindir/('clang++-'+major)
    cxx_real=Path(real).with_name('clang++')
    if not cxx_real.is_file():
        candidate=shutil.which('clang++-'+major)
        if not candidate: raise RuntimeError('matching clang++ not found')
        cxx_real=Path(candidate)
    cxx.write_text('#!/bin/sh\nexec '+shlex.quote(str(cxx_real))+' "$@"\n'); cxx.chmod(0o755)
    config['root']=str(root); config['toolchain']['clang']=str(frontend); config['build']['keep_units']=True
    # Multiple capture passes run within the builder's per-unit compiler timeout.
    config['build']['compile_timeout']=max(int(config['build'].get('compile_timeout',120)),a.compile_timeout)
    out.parent.mkdir(parents=True,exist_ok=True); out.write_text(yaml.safe_dump(config,sort_keys=False,allow_unicode=True))
    print(json.dumps({'config':str(out),'root':str(root),'store':str(store),'wrapper':str(wrapper),'git_root':str(repos),'real_clang':real},indent=2))

def inputs(paths):
    for x in paths:
        p=Path(x)
        if p.is_dir():
            for s in ('train','validation','test'):
                q=p/(s+'.jsonl')
                if q.is_file(): yield q
        elif p.is_file(): yield p
        else: raise FileNotFoundError(p)
def audit(a):
    counts=collections.Counter(); examples={}; seen=set(); units=set()
    for p in inputs(a.inputs):
        with p.open() as f:
            for line in f:
                if not line.strip(): continue
                row=json.loads(line); sid=row['sample_id']
                if sid in seen: continue
                seen.add(sid); counts['rows']+=1; ok=True
                for side in ('before','after'):
                    try:
                        rec=load_side(a.store,row,side)
                        for h in (rec['preprocessed_sha256'],rec['plain_sha256'],rec['macro_trace_sha256'],rec['macro_index_sha256'],rec['source_sha256'],*(x['sha256'] for x in rec['dependencies'])):
                            if not blob_path(a.store,h).is_file(): raise ValueError('missing_blob')
                        if a.deep and rec['command_id'] not in units:
                            for h in set([rec['preprocessed_sha256'],rec['plain_sha256'],rec['macro_trace_sha256'],rec['macro_index_sha256'],*(x['sha256'] for x in rec['dependencies'])]): get(a.store,h)
                        units.add(rec['command_id']); counts['sides_ok']+=1
                    except (ValueError,OSError,KeyError) as e:
                        ok=False; k=str(e).split(':')[0]; counts[k]+=1; examples.setdefault(k,{'sample_id':sid,'side':side,'detail':str(e)})
                counts['rows_ok' if ok else 'rows_failed']+=1
    result={'counts':dict(counts),'captured_commands_used':len(units),'examples':examples}; print(json.dumps(result,indent=2,ensure_ascii=False))
    if a.report: atomic(Path(a.report),json.dumps(result,indent=2,ensure_ascii=False).encode()+b'\n')
    return 1 if counts['rows_failed'] or not counts['rows'] else 0

def extract(a):
    found=None
    for p in inputs(a.inputs):
        with p.open() as f:
            for line in f:
                if line.strip():
                    row=json.loads(line)
                    if row.get('sample_id')==a.sample_id:
                        found=row; break
        if found is not None: break
    if found is None: raise ValueError('sample_id not found')
    rec=load_side(a.store,found,a.side); out=Path(a.out).resolve()
    if out.exists(): raise FileExistsError(out)
    out.parent.mkdir(parents=True,exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix=out.name+'.tmp-',dir=out.parent))
    try:
        for name,key in [('unit.i','preprocessed_sha256'),('unit.plain.i','plain_sha256'),('unit.macros.i','macro_trace_sha256'),('macros.txt','macro_index_sha256'),('original.c','source_sha256')]:
            (stage/name).write_bytes(get(a.store,rec[key]))
        deps=stage/'dependencies'; deps.mkdir(); index=[]
        for x in rec['dependencies']:
            local=x['sha256']+'.blob'; dest=deps/local
            if not dest.exists(): dest.write_bytes(get(a.store,x['sha256']))
            index.append({**x,'extracted_path':'dependencies/'+local})
        (stage/'dependencies.json').write_text(json.dumps(index,indent=2,ensure_ascii=False)+'\n')
        (stage/'context.json').write_text(json.dumps({**rec,'sample_id':a.sample_id,'side':a.side,'project':found.get('project'),'commit':found.get('commit_'+a.side)},indent=2,ensure_ascii=False)+'\n')
        stage.rename(out); print(out)
    finally:
        if stage.exists(): shutil.rmtree(stage)
    return 0

def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='cmd',required=True)
    s=sub.add_parser('setup'); s.add_argument('--config',required=True); s.add_argument('--root',required=True); s.add_argument('--git-root',required=True); s.add_argument('--out-config',required=True); s.add_argument('--store'); s.add_argument('--real-clang',default='clang-18'); s.add_argument('--compile-timeout',type=int,default=600); s.add_argument('--capture-timeout',type=int,default=120); s.add_argument('--max-mb',type=int,default=256)
    c=sub.add_parser('compiler'); c.add_argument('--real-clang',required=True); c.add_argument('--store',required=True); c.add_argument('--timeout',type=int,default=120); c.add_argument('--max-mb',type=int,default=256); c.add_argument('argv',nargs=argparse.REMAINDER)
    d=sub.add_parser('audit'); d.add_argument('--inputs',nargs='+',required=True); d.add_argument('--store',required=True); d.add_argument('--report'); d.add_argument('--deep',action='store_true')
    e=sub.add_parser('extract'); e.add_argument('--inputs',nargs='+',required=True); e.add_argument('--store',required=True); e.add_argument('--sample-id',required=True); e.add_argument('--side',choices=('before','after'),required=True); e.add_argument('--out',required=True)
    a=p.parse_args()
    if a.cmd=='setup': setup(a); return 0
    if a.cmd=='audit': return audit(a)
    if a.cmd=='extract': return extract(a)
    argv=a.argv[1:] if a.argv and a.argv[0]=='--' else a.argv
    if not ('-emit-llvm' in argv and '-S' in argv and any(x.endswith('.c') and not x.startswith('-') for x in argv) and any(x.endswith('.ll') and not x.startswith('-') for x in argv)):
        return subprocess.call([a.real_clang,*argv])
    try: return capture(a.real_clang,a.store,argv,a.timeout,a.max_mb*1024*1024)
    except Exception as e: print('PATCHDEC_CONTEXT_CAPTURE_FAILED:',str(e),file=sys.stderr); return 86
if __name__=='__main__': sys.exit(main())
