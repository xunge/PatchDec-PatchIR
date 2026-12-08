import argparse
import json
import os
from pathlib import Path
import sys
from .driver import Toolchain, PatchIRError, normalize, compare, batch, function_diff

def main():
    p=argparse.ArgumentParser(description='PatchIR LLVM 18 normalization and pair analysis')
    p.add_argument('--plugin',type=Path,default=Path(os.environ.get('PATCHIR_PLUGIN',Path(__file__).resolve().parents[1]/'build/PatchIR.so')))
    p.add_argument('--opt',default='opt')
    p.add_argument('--timeout',type=int,default=120)
    sub=p.add_subparsers(dest='command',required=True)
    n=sub.add_parser('normalize'); n.add_argument('input',type=Path); n.add_argument('-o','--output',required=True,type=Path); n.add_argument('--raw',action='store_true')
    v=sub.add_parser('verify'); v.add_argument('input',type=Path)
    c=sub.add_parser('compare'); c.add_argument('before',type=Path); c.add_argument('after',type=Path); c.add_argument('-o','--output',required=True,type=Path); c.add_argument('--raw',action='store_true'); c.add_argument('--label',choices=['unknown','equivalent','different'],default='unknown')
    b=sub.add_parser('batch'); b.add_argument('manifest',type=Path); b.add_argument('-o','--output',required=True,type=Path); b.add_argument('--raw',action='store_true')
    f=sub.add_parser('function-diff',help='write only the complete main-function diff, without comments')
    f.add_argument('before',type=Path); f.add_argument('after',type=Path)
    f.add_argument('-o','--output',required=True,type=Path); f.add_argument('--function')
    f.add_argument('--lossless',action='store_true',help='retain LLVM instruction representation and attributes')
    f.add_argument('--audit-dir',type=Path,help='save original LLVM, complete PIR and alignment separately')
    f.add_argument('--diagnostic-lines',action='store_true',help='hide constant __assert_fail line arguments in the model view (lossy)')
    f.add_argument('--diagnostic-policy',type=Path,help='JSON rules selecting exact constant integer call arguments to hide (lossy)')
    a=p.parse_args()
    tc=Toolchain(a.plugin,a.opt,a.timeout)
    try:
        tc.check()
        if a.command=='normalize':
            r=normalize(tc,a.input,a.output,a.raw); print(json.dumps({'output':str(a.output),'seconds':r['seconds']}))
        elif a.command=='verify': tc.verify(a.input); print('LLVM verification passed (not an equivalence proof)')
        elif a.command=='compare': print(json.dumps(compare(tc,a.before,a.after,a.output,a.label,a.raw),indent=2))
        elif a.command=='function-diff': print(json.dumps(function_diff(tc,a.before,a.after,a.output,a.function,a.lossless,a.audit_dir,a.diagnostic_lines,a.diagnostic_policy),indent=2))
        else:
            r=batch(tc,a.manifest,a.output,a.raw)
            print(json.dumps({k:v for k,v in r.items() if k!='cases'},indent=2))
            return 1 if r['failed'] else 0
    except (PatchIRError,OSError,ValueError) as e:
        print(f'patchir: error: {e}',file=sys.stderr); return 1
    return 0

if __name__=='__main__': sys.exit(main())
