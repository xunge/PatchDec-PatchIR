#!/usr/bin/env python3
"""Inference-side input projection. No source or AST required. ET_REL x86-64 only."""
import argparse,json
from pathlib import Path
import binary32 as b
import function_only as fo

def main():
    p=argparse.ArgumentParser();p.add_argument('--before',required=True);p.add_argument('--after',required=True);p.add_argument('--function',required=True);p.add_argument('--objdump',default='llvm-objdump-14');p.add_argument('--readelf',default='readelf');p.add_argument('--timeout',type=int,default=120);p.add_argument('--max-mb',type=int,default=256);p.add_argument('--allow-stdlib',action='store_true');p.add_argument('--assembly-mode',choices=['function-only','full-semantic'],default='function-only');p.add_argument('--out');a=p.parse_args()
    cfg={'objdump':a.objdump,'readelf':a.readelf,'timeout':a.timeout,'max_bytes':a.max_mb*1024*1024};row={'function_name':a.function,'metadata':{'object_before':a.before,'object_after':a.after}}
    x,y=(b.Binary(row,z,cfg) for z in ('before','after'));mapping,kinds,_=(fo.pair if a.assembly_mode=='function-only' else b.pair)(x,y,a.allow_stdlib)
    if a.assembly_mode=='function-only':
        aa,qa=fo.render(x,mapping);bb,qb=fo.render(y,mapping);extra={'projection':{'before':qa,'after':qb}}
    else:
        aa,bb,blocks=b.render_pair(x,y,mapping);extra={'block_alignment':blocks}
    result={'assembly_mode':a.assembly_mode,'function_symbol_mapping':{n:v for n,v in mapping.items() if n==x.target or kinds.get(n)=='func'},'assembly_normalized_before':aa,'assembly_normalized_after':bb,'binary_symbol_mapping':{'symbols':mapping,'kinds':kinds},'binary_validation':{'before':x.quality,'after':y.quality,**extra},'unresolved_data':{'before':x.unresolved_data,'after':y.unresolved_data}}
    text=json.dumps(result,ensure_ascii=False,indent=2)+'\n'
    if a.out:
        with Path(a.out).open('x',encoding='utf-8') as f:f.write(text)
    else:print(text,end='')
if __name__=='__main__':main()
