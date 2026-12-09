import argparse
import concurrent.futures as cf
import json
import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path
from .common import file_sha, digest, write_json
from .store import create,connect,report,discard_empty_index
from .augment import augment
from .progress import emit as progress
from .export import publish
from patchir.toolchain import Toolchain
from .resources import resource_slot

def limited_augment(row,cfg):
    with resource_slot('patchir'):
        return augment(row,cfg)

ROOT=Path(__file__).resolve().parents[1]

def code_digest():
    return digest([(str(p.relative_to(ROOT)),file_sha(p)) for directory in ('patchir','patchdec_pipeline','patchdec_assembly','cpp') for p in sorted((ROOT/directory).glob('*')) if p.suffix in ('.py','.cpp','.h')])

def do_build(a):
    if a.patchir_profile=='lite' and a.view!='model':
        raise ValueError('PatchIR-Lite requires --view model; native IR is never projected')
    opt=shutil.which(a.opt)
    if not opt:raise FileNotFoundError(a.opt)
    plugin=Path(a.plugin).resolve();Toolchain(plugin,opt,a.timeout).check()
    maps=[]
    for m in a.unit_path_map:
        if '=' not in m:raise ValueError('--unit-path-map OLD=NEW')
        old,new=m.split('=',1)
        if not old or not new:raise ValueError('empty path map')
        maps.append([str(Path(old).resolve()),str(Path(new).resolve())])
    version=subprocess.check_output([opt,'--version'],text=True)
    cfg={'plugin':str(plugin),'plugin_sha256':file_sha(plugin),'opt':str(Path(opt).resolve()),'opt_version':version,
         'code_sha256':code_digest(),'timeout':a.timeout,'raw':a.raw,'view':a.view,'patchir_profile':a.patchir_profile,'max_module_mb':a.max_module_mb,
         'unit_root':str(Path(a.unit_root).resolve()),'unit_maps':maps,
         'scratch':str(Path(a.scratch).resolve()) if a.scratch else None,
         'audit_dir':str(Path(a.audit_dir).resolve()) if a.audit_dir else None}
    if cfg['scratch']:Path(cfg['scratch']).mkdir(parents=True,exist_ok=True)
    if a.jobs<1 or a.max_module_mb<1 or a.timeout<1 or a.limit_per_project_opt<0:raise ValueError('invalid positive limits')
    resume=a.resume
    if resume and Path(a.cache).exists() and discard_empty_index(a.cache):resume=False
    db=create(a.cache,a.inputs,cfg,resume,a.limit_per_project_opt)
    try:
        if a.retry_failed:
            with db:db.execute("UPDATE rows SET status='pending',error=NULL WHERE status='failed'")
        total=db.execute("SELECT COUNT(*) FROM rows WHERE selected=1").fetchone()[0];done=db.execute("SELECT COUNT(*) FROM rows WHERE status IN ('ok','failed')").fetchone()[0]
        progress('patchir',done,total)
        print(f'Indexed {total} selected rows; {done} finished',flush=True)
        # Bounded worker queue, one DB writer. No repeated compilation or
        # in-memory copy of entire dataset; each successful row commits.
        with cf.ThreadPoolExecutor(max_workers=a.jobs) as pool:
            while True:
                batch=db.execute("SELECT sid,payload FROM rows WHERE status='pending' AND selected=1 ORDER BY sid LIMIT ?",(max(1,a.jobs*2),)).fetchall()
                if not batch:break
                jobs={pool.submit(limited_augment,json.loads(p),cfg):sid for sid,p in batch}
                for f in cf.as_completed(jobs):
                    sid=jobs[f]
                    try:r=f.result();status='ok';error=None;payload=json.dumps(r,ensure_ascii=False)
                    except Exception as e:status='failed';error=f'{type(e).__name__}: {e}'[:4000];payload=None
                    with db:db.execute('UPDATE rows SET status=?,result=?,error=? WHERE sid=?',(status,payload,error,sid))
                    done+=1
                    progress('patchir',done,total,failed=db.execute("SELECT COUNT(*) FROM rows WHERE status='failed'").fetchone()[0])
                    if done%25==0 or done==total:print(f'{done}/{total}',flush=True)
        result=report(db);result['failed_examples']=[{'sample_id':s,'error':e} for s,e in db.execute("SELECT sid,error FROM rows WHERE status='failed' LIMIT 30")]
        write_json(str(a.cache)+'.report.json',result);print(json.dumps(result['statuses'],indent=2))
    finally:db.close()


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__ or 'PatchDec + PatchIR preprocessing');subs=p.add_subparsers(dest='cmd',required=True)
    s=subs.add_parser('build',help='global preflight + PatchIR augmentation (resumable)')
    s.add_argument('--inputs',nargs='+',required=True);s.add_argument('--cache',required=True)
    s.add_argument('--opt',default='opt-18');s.add_argument('--plugin',default=str(ROOT/'build/PatchIR.so'));s.add_argument('--jobs',type=int,default=4)
    s.add_argument('--timeout',type=int,default=300);s.add_argument('--max-module-mb',type=int,default=64);s.add_argument('--scratch');s.add_argument('--audit-dir')
    s.add_argument('--unit-root',default=os.getcwd());s.add_argument('--unit-path-map',action='append',default=[])
    s.add_argument('--view',choices=('model','native'),default='model');s.add_argument('--raw',action='store_true');s.add_argument('--resume',action='store_true');s.add_argument('--retry-failed',action='store_true');s.add_argument('--limit-per-project-opt',type=int,default=0)
    s.add_argument('--patchir-profile',choices=('full','lite'),default='full')
    s=subs.add_parser('project-patchir',help='offline Full to Lite projection; no compiler or matching')
    s.add_argument('--input',required=True);s.add_argument('--out',required=True)
    s.add_argument('--jobs',type=int,default=4);s.add_argument('--batch-size',type=int,default=128)
    s.add_argument('--work-root');s.add_argument('--resume',action='store_true')
    s.add_argument('--progress',action=argparse.BooleanOptionalAction,default=True)
    s=subs.add_parser('audit-profile',help='audit Lite model consistency, not native LLVM validity')
    s.add_argument('--input',required=True);s.add_argument('--full',required=True);s.add_argument('--report')
    s=subs.add_parser('compare-patchir',help='paired Full/Lite actual tokenizer statistics')
    s.add_argument('--full',required=True);s.add_argument('--lite',required=True)
    s.add_argument('--tokenizer',required=True);s.add_argument('--out',required=True)
    s=subs.add_parser('export',help='export baseline, augmented, matched cohorts, SFT');s.add_argument('--cache',required=True);s.add_argument('--out',required=True)
    s=subs.add_parser('stats');s.add_argument('--cache',required=True)
    s=subs.add_parser('audit');s.add_argument('--input',required=True);s.add_argument('--report');s.add_argument('--verify-native',action='store_true');s.add_argument('--opt',default='opt-18');s.add_argument('--timeout',type=int,default=300)
    s=subs.add_parser('tokens');s.add_argument('--input',required=True);s.add_argument('--tokenizer',required=True);s.add_argument('--report',required=True);s.add_argument('--limits',nargs='+',type=int,default=[4096,8192,16384,32768]);s.add_argument('--chat-template',action='store_true')
    a=p.parse_args(argv)
    if a.cmd=='build':do_build(a)
    elif a.cmd=='project-patchir':
        from .project_dataset import project_dataset
        result=project_dataset(a.input,a.out,jobs=a.jobs,batch_size=a.batch_size,progress=a.progress,resume=a.resume,work_root=a.work_root)
        print(json.dumps(result,ensure_ascii=False,indent=2))
    elif a.cmd=='audit-profile':
        from .project_dataset import audit_projected_dataset
        result=audit_projected_dataset(a.input,a.full)
        if a.report:write_json(a.report,result)
        print(json.dumps(result,ensure_ascii=False,indent=2));return int(bool(result['issues']))
    elif a.cmd=='compare-patchir':
        from .lite_analysis import compare_profiles
        result=compare_profiles(a.full,a.lite,a.tokenizer,a.out)
        print(json.dumps(result['counts'],ensure_ascii=False,indent=2))
    elif a.cmd=='audit':
        from .audit import audit
        result=audit(a.input,a.verify_native,a.opt,a.timeout)
        if a.report:write_json(a.report,result)
        print(json.dumps(result,ensure_ascii=False,indent=2));return int(bool(result['issues']))
    elif a.cmd=='tokens':
        from .tokens import analyze
        result=analyze(a.input,a.tokenizer,a.limits,a.chat_template);write_json(a.report,result);print(json.dumps(result,indent=2));return 0
    else:
        if not Path(a.cache).is_file():raise FileNotFoundError(a.cache)
        db=connect(a.cache)
        try:
            if a.cmd=='export':print(json.dumps(publish(db,a.out)['comparison'],indent=2))
            else:print(json.dumps(report(db),ensure_ascii=False,indent=2))
        finally:db.close()
    return 0

if __name__=='__main__':sys.exit(main())
