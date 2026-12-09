#!/usr/bin/env python3
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from patchdec_pipeline.lite_v2_globals import audit_global_references
from patchdec_pipeline.common import write_json
if __name__=='__main__':
    p=argparse.ArgumentParser(description='Read-only IR-only alias and actual ELF relocation evidence')
    p.add_argument('--work-cache',required=True);p.add_argument('--layout-helper',required=True);p.add_argument('--out',required=True)
    p.add_argument('--objdump',default='llvm-objdump-18')
    a=p.parse_args();r=audit_global_references(a.work_cache,a.layout_helper,a.objdump);write_json(a.out,r)
    print(json.dumps({'records':len(r['evidence']),'reliable':sum(e['reliable_object_identity'] for e in r['evidence'])}))
