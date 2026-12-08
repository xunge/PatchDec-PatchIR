#!/usr/bin/env python3
"""Compare common raw sample IDs without computing assembly diffs."""
import argparse,collections,json,sqlite3
from pathlib import Path

def main():
    p=argparse.ArgumentParser();p.add_argument('--v322-cache',required=True);p.add_argument('--v323-cache',required=True);a=p.parse_args()
    db=sqlite3.connect(':memory:')
    for name,path in [('a',a.v322_cache),('b',a.v323_cache)]:
        db.execute('ATTACH DATABASE ? AS '+name,(Path(path).resolve().as_uri()+'?mode=ro',))
    counts=collections.Counter();lost=collections.Counter();recovered=collections.Counter();flags={v:collections.Counter() for v in ('v322','v323')};pairs={v:set() for v in flags};trainpairs={v:set() for v in flags}
    for sid,key,x,y in db.execute('SELECT a.result.sample_id,a.result.pair_key,a.result.payload,b.result.payload FROM a.result JOIN b.result USING(sample_id)'):
        x,y=json.loads(x),json.loads(y);counts['overlap']+=1
        for version,r in [('v322',x),('v323',y)]:
            if not r['ok']:continue
            q=r['normalization_quality'];counts[version+'_retained']+=1;pairs[version].add(key);flags[version].update(q.get('flags',[]))
            if q.get('training_eligible'):counts[version+'_pre_conflict_training_eligible']+=1;trainpairs[version].add(key)
        if not x['ok'] and y['ok']:recovered[x.get('reason','unknown')]+=1
        if x['ok'] and not y['ok']:lost[y.get('reason','unknown')]+=1
        if x['ok'] and y['ok']:
            counts['common_retained']+=1
            for v,r in [('v322',x),('v323',y)]:
                asm=[r['assembly_normalized_'+z] for z in ('before','after')];counts[v+'_input_bytes_common']+=sum(len(s.encode()) for s in asm);counts[v+'_input_lines_common']+=sum(len(s.splitlines()) for s in asm);counts[v+'_source_changed_lines_common']+=sum(l.startswith(('+','-')) for l in r['source_canonical_diff'].splitlines());counts[v+'_variants_with_negative_relocations']+=int(any('reloc +-' in s for s in asm));counts[v+'_rows_with_asm_diff_field']+=int('assembly_normalized_diff' in r)
    for v in pairs:counts[v+'_retained_pairs']=len(pairs[v]);counts[v+'_pre_conflict_training_pairs']=len(trainpairs[v])
    print(json.dumps({'counts':dict(counts),'quality_flags':{v:dict(c) for v,c in flags.items()},'recovered_by_v322_reason':dict(recovered),'lost_by_v323_reason':dict(lost),'scope':'Common sample_id intersection. Eligibility here precedes export-time conflicts, consistency and artifact checks; use manifests for final counts. Input sizes count both complete assemblies, not diffs.'},indent=2));db.close()
if __name__=='__main__':main()
