"""Four-profile read-only compact address regression with a real tokenizer."""
import csv
import json
from collections import Counter
from pathlib import Path
from .common import changed,roundtrip,file_sha,write_json
from .lite_analysis import read_dataset,load_tokenizer
from .task_data import task_quality
from patchir.lite_v2 import validate_graph
from patchir.minimal_diff import edit_distance


def compare_compact(paths,tokenizer,out,*,work_cache=None,layout_helper=None):
    if tuple(paths)!=('full','v1','v2','compact'):raise ValueError('four ordered profiles required')
    datasets={};records={};issues=[]
    for name,path in paths.items():datasets[name],records[name]=read_dataset(path)
    ids=set(datasets['full'])
    if any(set(rows)!=ids for rows in datasets.values()):raise ValueError('profile sample ID mismatch')
    encoder,token_info=load_tokenizer(tokenizer)
    tok=lambda text:len(encoder.encode(text,add_special_tokens=False).ids)
    samples=[]
    for sid in sorted(ids):
        split,full=datasets['full'][sid]
        sample={'sample_id':sid,'patch_id':full['patch_id'],'optimization':full['optimization'],'split':split,'metrics':{},'structure':{},'checks':{}}
        for name,rows in datasets.items():
            s,row=rows[sid]
            if s!=split or any(row[k]!=v for k,v in full.items() if not k.startswith('patchir_')):raise ValueError('non-IR field or split mismatch')
            metrics={};graphs={};errors=[]
            for side in ('before','after','diff'):
                text=row['patchir_'+side]
                metrics.update({side+'_characters':len(text),side+'_lines':len(text.splitlines()),side+'_tokens':tok(text)})
            metrics['diff_changed_lines']=changed(row['patchir_diff'])
            metrics['ir_pair_input_tokens']=tok(row['patchir_before']+'\n\n'+row['patchir_after'])
            metrics['asm_pair_input_tokens']=tok(row['assembly_normalized_before']+'\n\n'+row['assembly_normalized_after'])
            metrics['c_diff_output_tokens']=tok(row['source_normalized_diff'])
            metrics['c_changed_lines']=changed(row['source_normalized_diff'])
            roundtrip(row['patchir_diff'],row['patchir_before'],row['patchir_after'])
            if metrics['diff_changed_lines']!=edit_distance(row['patchir_before'],row['patchir_after']):errors.append('non-minimal diff')
            for side in ('before','after'):
                g=validate_graph(row['patchir_'+side]);graphs[side]=g['counts'];errors.extend(g['issues'])
            sample['metrics'][name]=metrics;sample['structure'][name]=graphs;sample['checks'][name]={'success':not errors,'errors':errors}
            if errors:issues.append({'sample_id':sid,'profile':name,'errors':errors})
        samples.append(sample)
    def totals(items):
        return {n:dict(sum((Counter(s['metrics'][n]) for s in items),Counter())) for n in paths}
    quality={n:task_quality(rows) for n,rows in records.items()}
    conflicts={n:{t:{k:q[k] for k in ('conflict_groups','cross_split_groups')} for t,q in tasks.items()} for n,tasks in quality.items()}
    empty={n:sum(not changed(row['patchir_diff']) for _,_,row in rows) for n,rows in records.items()}
    root=Path(paths['compact']);manifest=json.loads((root/'manifest.json').read_text())
    from .compact_dataset import audit_compact
    audit=audit_compact(root,paths['full'],work_cache=work_cache,layout_helper=layout_helper)
    issues.extend(audit['issues'])
    report={'profiles':{n:{'path':str(Path(p).resolve()),'train_sha256':file_sha(Path(p)/'train.jsonl')} for n,p in paths.items()},
        'paired_samples':len(samples),'tokenizer':token_info,'token_scope':'Exact field text without chat wrappers; pair inputs joined with two newlines. ASM→IR output is patchir_diff; IR→C input is before/after pair and output is source_normalized_diff.',
        'overall':totals(samples),'by_optimization':{o:totals([s for s in samples if s['optimization']==o]) for o in ('O0','O1','O2','O3')},
        'structural_totals':{n:dict(sum((Counter(s['structure'][n][side]) for s in samples for side in ('before','after')),Counter())) for n in paths},
        'task_quality':conflicts,'new_conflict_groups_vs_full':{n:{t:q['conflict_groups']-conflicts['full'][t]['conflict_groups'] for t,q in tasks.items()} for n,tasks in conflicts.items()},
        'empty_patches':empty,'projection_audit':audit,'fallback_reasons':manifest['fallback_reasons'],'address_protocol':manifest['address_protocol'],
        'projection_failures':manifest['projection_failures'],'issues':issues,'samples':samples}
    total=report['overall']
    report['token_reductions']={base:{key:1-total['compact'][key]/total[base][key] if total[base][key] else 0 for key in ('before_tokens','after_tokens','diff_tokens','ir_pair_input_tokens','asm_pair_input_tokens','c_diff_output_tokens')} for base in ('full','v1','v2')}
    out=Path(out)
    if out.exists():raise FileExistsError(out)
    out.mkdir(parents=True);write_json(out/'report.json',report)
    with (out/'samples.csv').open('w') as f:
        fields=['sample_id','patch_id','optimization']+[n+'_'+k for n in paths for k in total[n]]
        writer=csv.DictWriter(f,fields);writer.writeheader()
        for s in samples:writer.writerow({**{k:s[k] for k in fields[:3]},**{n+'_'+k:v for n,m in s['metrics'].items() for k,v in m.items()}})
    return report
