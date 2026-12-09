#!/usr/bin/env python3
"""Actual tokenizer comparison of immutable Full/V1/V2 and each rule alone."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from patchdec_pipeline.lite_v2_analysis import compare_v2
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('full','v1','v2','tokenizer','out'):p.add_argument('--'+k,required=True)
    p.add_argument('--work-cache');p.add_argument('--layout-helper');p.add_argument('--ablations',action=argparse.BooleanOptionalAction,default=True)
    a=p.parse_args();r=compare_v2(a.full,a.v1,a.v2,a.tokenizer,a.out,work_cache=a.work_cache,layout_helper=a.layout_helper,ablations=a.ablations)
    print(json.dumps({'counts':r['counts'],'paired_samples':r['paired_samples'],'empty_patches':r['empty_patches'],'issues':r['issues']},indent=2))
