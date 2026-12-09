"""Full/V1/V2 paired measurements and independent-rule ablations, no training."""
from collections import Counter
import json
from pathlib import Path
from .common import changed,roundtrip,write_json,file_sha
from .lite_analysis import read_dataset,load_tokenizer,distribution
from .task_data import task_quality
from .lite_v2_dataset import contexts_for
from patchir.lite_v2 import RULES,project_pair_v2,validate_graph
from patchir.minimal_diff import edit_distance


def compare_v2(full,v1,v2,tokenizer,out,*,work_cache=None,layout_helper=None,ablations=True):
    profiles={};records={}
    for name,path in [('full',full),('v1',v1),('v2',v2)]:profiles[name],records[name]=read_dataset(path)
    encoder,info=load_tokenizer(tokenizer);samples=[];failures=[]
    union=set().union(*(set(v) for v in profiles.values()))
    missing={name:sorted(union-set(rows)) for name,rows in profiles.items()}
    if any(missing.values()):failures.append({'error':'unpaired sample IDs','missing_sample_ids':missing})
    metrics={'lines':lambda x:len(x.splitlines()),'characters':len,'tokens':lambda x:len(encoder.encode(x,add_special_tokens=False).ids)}
    ids=set(profiles['full'])&set(profiles['v1'])&set(profiles['v2'])
    for sid in sorted(ids):
        split,row=profiles['full'][sid];sample={k:row[k] for k in ('sample_id','patch_id','optimization','project')};sample.update(split=split,metrics={},checks={},structure={})
        for name in profiles:
            s,r=profiles[name][sid]
            if s!=split or {k:v for k,v in r.items() if not k.startswith('patchir_')}!={k:v for k,v in row.items() if not k.startswith('patchir_')}:raise ValueError('identity/non-IR mismatch')
            for side in ('before','after','diff'):
                for metric,measure in metrics.items():sample['metrics'].setdefault(side+'_'+metric,{})[name]=measure(r['patchir_'+side])
            sample['metrics'].setdefault('diff_changed_lines',{})[name]=changed(r['patchir_diff'])
            issues=[];sample['structure'][name]={}
            for side in ('before','after'):
                graph=validate_graph(r['patchir_'+side]);issues.extend(graph['issues']);sample['structure'][name][side]=graph['counts']
                if name=='v1':
                    from patchir.lite import project_lite
                    expected,proof=project_lite(row['patchir_'+side])
                    if not proof['success'] or expected!=r['patchir_'+side]:issues.append('frozen V1 rule mismatch')
            try:
                roundtrip(r['patchir_diff'],r['patchir_before'],r['patchir_after'])
                if changed(r['patchir_diff'])!=edit_distance(r['patchir_before'],r['patchir_after']):issues.append('not minimum diff')
            except ValueError as exc:issues.append(str(exc))
            sample['checks'][name]={'success':not issues,'issues':issues}
            if issues:failures.append({'sample_id':sid,'profile':name,'issues':issues})
        samples.append(sample)
    def aggregate(items):
        return {metric:{name:{'total':sum(s['metrics'][metric][name] for s in items),**distribution([s['metrics'][metric][name] for s in items])} for name in profiles} for metric in (samples[0]['metrics'] if samples else [])}
    gates={name:task_quality(rows) for name,rows in records.items()}
    conflicts={name:{task:{'conflict_groups':q['conflict_groups'],'cross_split_groups':q['cross_split_groups'],'eligible_rows':len(q['eligible_sample_ids'])} for task,q in tasks.items()} for name,tasks in gates.items()}
    empty={name:sum(not changed(r['patchir_diff']) for _,_,r in rows) for name,rows in records.items()}
    report={'schema':'full-v1-v2-comparison-v1','analysis_code_sha256':file_sha(__file__),'tokenizer':info,'counts':{name:len(rows) for name,rows in records.items()},'paired_samples':len(samples),'missing_sample_ids':missing,
        'independent_patches':len({(s['project'],s['patch_id']) for s in samples}),'by_optimization_counts':dict(Counter(s['optimization'] for s in samples)),
        'overall':aggregate(samples),'by_optimization':{o:aggregate([s for s in samples if s['optimization']==o]) for o in ('O0','O1','O2','O3')},
        'task_quality':conflicts,'empty_patches':empty,'issues':failures,'ablations':{},
        'new_conflict_groups_vs_full':{n:{t:q['conflict_groups']-conflicts['full'][t]['conflict_groups'] for t,q in v.items()} for n,v in conflicts.items()},
        'warning':'Metrics measure representation, not training gains or LLVM semantic equivalence.'}
    report['structural_totals']={name:dict(sum((Counter(s['structure'][name][side]) for s in samples for side in ('before','after')),Counter())) for name in profiles}
    if Path(v2).is_dir() and (Path(v2)/'manifest.json').is_file():
        from .lite_v2_dataset import audit_v2
        report['v2_rule_replay_audit']=audit_v2(v2,full,work_cache=work_cache,layout_helper=layout_helper)
        report['issues'].extend(report['v2_rule_replay_audit']['issues'])
    report['weighted_reductions_vs_full']={key:{n:(values['full']['total']-values[n]['total'])/values['full']['total'] if values['full']['total'] else 0 for n in ('v1','v2')} for key,values in report['overall'].items()}
    if ablations:
        for rule in RULES:
            rows=[];effects=[];skipped=Counter();errors=[]
            for split,n,r in records['full']:
                contexts,diagnostics=contexts_for(r,split,work_cache,layout_helper) if rule=='normalize-address-expressions' else ({},[])
                pair=project_pair_v2(r['patchir_before'],r['patchir_after'],[rule],contexts)
                if not pair['projection_quality']['success']:errors.append({'sample_id':r['sample_id'],'errors':pair['projection_quality']['errors']});continue
                projected=dict(r)
                for side in ('before','after','diff'):projected['patchir_'+side]=pair['patchir_lite_'+side]
                effect={'sample_id':r['sample_id'],'optimization':r['optimization']}
                for side in ('before','after','diff'):
                    for key,func in metrics.items():effect[side+'_'+key]={'full':func(r['patchir_'+side]),'rule':func(projected['patchir_'+side])}
                effect['diff_changed_lines']={'full':changed(r['patchir_diff']),'rule':changed(projected['patchir_diff'])}
                effects.append(effect);rows.append((split,n,projected))
                for side in ('before','after'):
                    for failure in pair['projection_quality'][side]['skipped']:skipped[failure['reason']]+=1
            def summary(items):
                result={}
                for key in (effects[0] if effects else {}):
                    if key in ('sample_id','optimization'):continue
                    result[key]={p:{'total':sum(e[key][p] for e in items),**distribution([e[key][p] for e in items])} for p in ('full','rule')}
                return result
            quality=task_quality(rows)
            report['ablations'][rule]={'overall':summary(effects),'by_optimization':{o:summary([e for e in effects if e['optimization']==o]) for o in ('O0','O1','O2','O3')},
                'task_quality':{t:{'conflict_groups':q['conflict_groups'],'eligible_rows':len(q['eligible_sample_ids'])} for t,q in quality.items()},
                'empty_patches':sum(not changed(r['patchir_diff']) for _,_,r in rows),'fallback_reasons':dict(skipped),'failures':errors,'samples':effects}
            report['ablations'][rule]['weighted_reductions_vs_full']={k:(v['full']['total']-v['rule']['total'])/v['full']['total'] if v['full']['total'] else 0 for k,v in report['ablations'][rule]['overall'].items()}
    out=Path(out)
    if out.exists():raise FileExistsError(out)
    out.mkdir(parents=True)
    write_json(out/'report.json',report)
    (out/'samples.jsonl').write_text(''.join(json.dumps(s,ensure_ascii=False)+'\n' for s in samples))
    return report
