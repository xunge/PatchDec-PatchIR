#!/usr/bin/env python3
"""Compare immutable minimal datasets and verified work-cache diagnostics."""
import argparse
from collections import Counter,defaultdict
import json
from pathlib import Path
import sqlite3
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from patchdec_pipeline.common import changed,full_diff,roundtrip,file_sha
from patchdec_pipeline.minimal import IDENTITY,CONTENT
from patchdec_pipeline.store import raw_source_endpoint_hash


def load(root):
    result={};splits={}
    for split in ('train','validation','test'):
        p=Path(root)/(split+'.jsonl')
        for line in p.read_text().splitlines():
            r=json.loads(line);sid=r['sample_id']
            if sid in result:raise ValueError('duplicate sample_id: '+sid)
            result[sid]=r;splits[sid]=split
    return result,splits


def report(before,after,cache,out):
    a,asplits=load(before);b,bsplits=load(after)
    if a.keys()!=b.keys():raise ValueError('published sample ids changed')
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    db=sqlite3.connect(Path(cache).resolve().as_uri()+'?mode=ro',uri=True)
    records=[];sources=defaultdict(set);patches=defaultdict(set)
    try:
        for sid in sorted(a):
            x,y=a[sid],b[sid]
            if set(y)!=set(IDENTITY+CONTENT):raise ValueError('not16 fields')
            frozen=[k for k in y if k not in ('source_normalized_diff','patchir_before','patchir_after','patchir_diff')]
            if any(x[k]!=y[k] for k in frozen):raise ValueError('source/ASM/identity changed: '+sid)
            for version in (x,y):
                for prefix in ('source_normalized','patchir'):
                    roundtrip(version[prefix+'_diff'],version[prefix+'_before'],version[prefix+'_after'])
            stored=db.execute('SELECT payload,result,status FROM rows WHERE sid=?',(sid,)).fetchone()
            if not stored or stored[2]!='ok':raise ValueError('working evidence absent')
            row,result=json.loads(stored[0]),json.loads(stored[1])
            common=result['patchir_quality'];obs=result.get('input_observability',{})
            for side in ('before','after'):sources[raw_source_endpoint_hash(y['source_'+side])].add(bsplits[sid])
            patches[y['project'],y['patch_id']].add(bsplits[sid])
            c={'sample_id':sid,'function':row['function_name'],'optimization':y['optimization'],
               'raw_source_changed_lines':changed(full_diff(x['source_before'],x['source_after'])),
               'c_diff_old':changed(x['source_normalized_diff']),'c_diff_new':changed(y['source_normalized_diff']),
               'c_line_baseline':changed(full_diff(y['source_normalized_before'],y['source_normalized_after'])),
               'patchir_diff_old':changed(x['patchir_diff']),'patchir_diff_new':changed(y['patchir_diff']),
               'source_roundtrip':True,'patchir_roundtrip':True,'source_and_assembly_unchanged':True,
               'original_modules_verified':common['original_modules_verified'],'native_full_modules_verified':common['native_full_modules_verified'],
               'source_diff_quality':row.get('source_diff_quality',{}),'input_observability':obs,
               'ssa_identity_retention_rate':common.get('alignment_quality',{}).get('ssa_identity_retention_rate')}
            if c['c_diff_new']>c['c_line_baseline']:raise ValueError('inflated C diff: '+sid)
            records.append(c)
    finally:db.close()
    def unique(rows,kind):
        if kind=='asm':return len({(r['assembly_normalized_before'],r['assembly_normalized_after']) for r in rows.values()})
        return len({r['patchir_diff'] for r in rows.values()})
    result={'samples':len(records),'patch_ids':len({(r['project'],r['patch_id']) for r in b.values()}),
            'target_functions':len({r['function'] for r in records}),
            'optimizations':dict(Counter(r['optimization'] for r in records)),
            'totals':{k:sum(r[k] for r in records) for k in ('raw_source_changed_lines','c_diff_old','c_diff_new','c_line_baseline','patchir_diff_old','patchir_diff_new')},
            'unique_asm_inputs':unique(b,'asm'),'unique_patchir_inputs_before':unique(a,'patchir'),'unique_patchir_inputs_after':unique(b,'patchir'),
            'raw_endpoint_cross_split':sum(len(s)>1 for s in sources.values()),'patch_cross_split':sum(len(s)>1 for s in patches.values()),
            'visibility_categories':dict(Counter(r['input_observability'].get('category','unknown') for r in records)),
            'source_assignments_with_reduced_null_store_delta':[r['sample_id'] for r in records if (r['input_observability'].get('ir_pipeline_null_store_delta_reduction') or 0)>0],
            'all_bidirectional_roundtrips':True,'all_source_assembly_unchanged':True,'cases':records,
            'scope':'Verifier and matched identity are not semantic equivalence; null-store deltas are aggregate evidence, no statement-level attribution; native artifacts verified by refresh/audit, cached eligible PIR reused where permitted'}
    (out/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    lines=['# Actual training sample regression','','| Function | Opt | C diff old → new | Line candidate | PIR old → new | Both reconstructions |','|---|---|---:|---:|---:|---|']
    for r in records:lines.append(f"| {r['function']} | {r['optimization']} | {r['c_diff_old']} → {r['c_diff_new']} | {r['c_line_baseline']} | {r['patchir_diff_old']} → {r['patchir_diff_new']} | pass |")
    lines+=['',json.dumps({k:v for k,v in result.items() if k not in ('cases','scope')},ensure_ascii=False,indent=2),'',result['scope']]
    (out/'report.md').write_text('\n'.join(lines)+'\n');return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for flag in ('before','after','cache','out'):p.add_argument('--'+flag,required=True)
    a=p.parse_args();r=report(a.before,a.after,a.cache,a.out);print(json.dumps({k:v for k,v in r.items() if k!='cases'},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
