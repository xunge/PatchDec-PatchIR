#!/usr/bin/env python3
"""Independent compact address view from frozen Full, no compilation or matching."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from patchir.lite_v2 import RULES
from patchir.compact_address import build_helper
from patchdec_pipeline.compact_dataset import project_dataset_compact,audit_compact


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',required=True);p.add_argument('--out')
    p.add_argument('--rules',nargs='+',choices=list(RULES)+['all','none'],default=['all'])
    p.add_argument('--work-cache');p.add_argument('--layout-helper');p.add_argument('--build-layout-helper',action='store_true')
    p.add_argument('--jobs',type=int,default=4);p.add_argument('--batch-size',type=int,default=8)
    p.add_argument('--work-root');p.add_argument('--resume',action='store_true')
    p.add_argument('--progress',action=argparse.BooleanOptionalAction,default=True)
    p.add_argument('--audit',help='existing V2 directory to audit against --input Full')
    a=p.parse_args()
    if a.rules in (['all'],['none']):rules=RULES if a.rules==['all'] else []
    elif 'all' in a.rules or 'none' in a.rules:p.error('all/none must be used alone')
    else:rules=a.rules
    if a.build_layout_helper:
        if not a.layout_helper:p.error('--build-layout-helper requires --layout-helper')
        build_helper(a.layout_helper)
    if a.audit:
        result=audit_compact(a.audit,a.input,work_cache=a.work_cache,layout_helper=a.layout_helper)
        print(json.dumps(result,ensure_ascii=False,indent=2));return int(bool(result['issues']))
    if not a.out:p.error('--out required without --audit')
    result=project_dataset_compact(a.input,a.out,rules,work_cache=a.work_cache,layout_helper=a.layout_helper,jobs=a.jobs,batch_size=a.batch_size,progress=a.progress,resume=a.resume,work_root=a.work_root)
    print(json.dumps(result,ensure_ascii=False,indent=2));return 0
if __name__=='__main__':raise SystemExit(main())
