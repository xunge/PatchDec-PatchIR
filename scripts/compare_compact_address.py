#!/usr/bin/env python3
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from patchdec_pipeline.compact_analysis import compare_compact
if __name__=='__main__':
    p=argparse.ArgumentParser(description='Four frozen profiles, real-tokenizer and structural checks')
    for k in ('full','v1','v2','compact','tokenizer','out'):p.add_argument('--'+k,required=True)
    p.add_argument('--work-cache');p.add_argument('--layout-helper')
    a=p.parse_args();r=compare_compact({k:getattr(a,k) for k in ('full','v1','v2','compact')},a.tokenizer,a.out,work_cache=a.work_cache,layout_helper=a.layout_helper)
    print(json.dumps({k:r[k] for k in ('paired_samples','overall','token_reductions','issues')},indent=2))
    raise SystemExit(bool(r['issues']))
