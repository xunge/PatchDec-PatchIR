"""Matched Full/Lite measurement using a real local model tokenizer."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import statistics
from .common import SPLITS, changed, file_sha, write_json, roundtrip
from .task_data import task_quality


def load_tokenizer(path):
    path=Path(path)
    if path.is_dir(): path=path/'tokenizer.json'
    if not path.is_file(): raise FileNotFoundError(path)
    from tokenizers import Tokenizer
    tokenizer=Tokenizer.from_file(str(path))
    return tokenizer, {'path':str(path.resolve()),'sha256':file_sha(path),'add_special_tokens':False}


def distribution(values):
    values=sorted(values)
    if not values: return {k:None for k in ('mean','median','p90','p95','p99','max')}
    def quantile(p):
        pos=(len(values)-1)*p;lo=int(pos);hi=min(lo+1,len(values)-1)
        return values[lo]+(values[hi]-values[lo])*(pos-lo)
    return {'mean':statistics.mean(values),'median':statistics.median(values),'p90':quantile(.9),'p95':quantile(.95),'p99':quantile(.99),'max':max(values)}


def summarize(pairs):
    full=sum(p['full'] for p in pairs);lite=sum(p['lite'] for p in pairs)
    return {'full':distribution([p['full'] for p in pairs]),'lite':distribution([p['lite'] for p in pairs]),
            'total_full':full,'total_lite':lite,'weighted_reduction':(full-lite)/full if full else 0,
            'reduction':distribution([(p['full']-p['lite'])/p['full'] if p['full'] else 0 for p in pairs])}


def read_dataset(path):
    path=Path(path); files=[(s,path/(s+'.jsonl')) for s in SPLITS] if path.is_dir() else [('train',path)]
    records={}; rows=[]
    for split,file in files:
        for n,line in enumerate(file.read_text().splitlines(),1):
            if not line.strip():continue
            row=json.loads(line);sid=row['sample_id']
            if sid in records: raise ValueError('duplicate sample_id: '+sid)
            records[sid]=(split,row);rows.append((split,n,row))
    return records,rows


def compare_profiles(full, lite, tokenizer, out):
    from patchir.lite import project_lite
    from patchir.minimal_diff import edit_distance
    f,fr=read_dataset(full);l,lr=read_dataset(lite)
    encoder,tokenizer_info=load_tokenizer(tokenizer)
    samples=[];attributes=Counter();byproject=defaultdict(Counter);byopt=defaultdict(Counter);functions=0;failures=[]
    for sid in sorted(f.keys() & l.keys()):
        fs,a=f[sid];ls,b=l[sid]
        if fs!=ls or {k:v for k,v in a.items() if k not in ('patchir_before','patchir_after','patchir_diff')}!={k:v for k,v in b.items() if k not in ('patchir_before','patchir_after','patchir_diff')}:
            raise ValueError('paired identity/non-PatchIR fields mismatch: '+sid)
        sample={'sample_id':sid,'project':a['project'],'patch_id':a['patch_id'],'optimization':a['optimization'],'split':fs,'metrics':{},'structural_audits':{}}
        for side in ('before','after'):
            projected,audit=project_lite(a['patchir_'+side]);sample['structural_audits'][side]=audit
            if not audit.get('success') or projected!=b['patchir_'+side]: failures.append({'sample_id':sid,'side':side,'errors':audit.get('errors',[]),'projected_text_matches':projected==b['patchir_'+side]})
            counts=audit.get('removed_attributes',{});attributes.update(counts);byproject[a['project']].update(counts);byopt[a['optimization']].update(counts);functions+=audit.get('function_count',0)
        try:
            roundtrip(b['patchir_diff'],b['patchir_before'],b['patchir_after'])
            if changed(b['patchir_diff'])!=edit_distance(b['patchir_before'],b['patchir_after']): raise ValueError('nonminimal Lite diff')
            sample['diff_audit']={'roundtrip':True,'minimal':True}
        except ValueError as exc:
            sample['diff_audit']={'roundtrip_and_minimal':False,'error':str(exc)}
            failures.append({'sample_id':sid,'side':'diff','errors':[str(exc)]})
        for field in ('before','after','diff'):
            av=a['patchir_'+field];bv=b['patchir_'+field]
            for metric,func in [('lines',lambda t:len(t.splitlines())),('characters',len),('tokens',lambda t:len(encoder.encode(t,add_special_tokens=False).ids))]:
                sample['metrics'][field+'_'+metric]={'full':func(av),'lite':func(bv)}
        sample['metrics']['diff_changed_lines']={'full':changed(a['patchir_diff']),'lite':changed(b['patchir_diff'])}
        samples.append(sample)
    def aggregate(items):
        return {key:summarize([s['metrics'][key] for s in items]) for key in (samples[0]['metrics'] if samples else [])}
    gates=task_quality(lr)
    full_gates=task_quality(fr)
    common_by_task={task:sorted(set(gates[task]['eligible_sample_ids']) & set(full_gates[task]['eligible_sample_ids'])) for task in gates}
    manifest_path=Path(lite)/'manifest.json' if Path(lite).is_dir() else None
    manifest=json.loads(manifest_path.read_text()) if manifest_path and manifest_path.exists() else {}
    report={'schema':'patchir-profile-comparison-v1','tokenizer':tokenizer_info,'counts':{
        'full_samples':len(f),'lite_samples':len(l),'common_samples':len(samples),'independent_patches':len({(s['project'],s['patch_id']) for s in samples}),
        'compilation_variants':len(samples),'by_optimization':dict(Counter(s['optimization'] for s in samples)),
        'by_project':dict(Counter(s['project'] for s in samples)), 'lite_empty_patches':sum(s['metrics']['diff_changed_lines']['lite']==0 for s in samples),
        'attribute_only_changes_disappeared':sum(s['metrics']['diff_changed_lines']['full']>0 and s['metrics']['diff_changed_lines']['lite']==0 for s in samples),
        'projection_failures':len(failures),'source_projection_failures':manifest.get('projection_failures',manifest.get('failed',0))},
        'overall':aggregate(samples),'by_optimization':{o:aggregate([s for s in samples if s['optimization']==o]) for o in ('O0','O1','O2','O3')},
        'removed_attributes':dict(attributes),'removed_attributes_by_project':{k:dict(v) for k,v in byproject.items()},
        'removed_attributes_by_optimization':{k:dict(v) for k,v in byopt.items()},'mean_removed_attributes_per_function':sum(attributes.values())/functions if functions else 0,
        'task_quality':gates,'full_task_quality':full_gates,'paired_common_sample_ids_by_task':common_by_task,'structural_failures':failures,'samples':samples,
        'scope':'Model projection consistency only; not LLVM semantic equivalence or native verification.'}
    report['counts']['label_conflicts_by_task']={task:sum('same_input_conflicting_labels' in reasons for reasons in data['rejected'].values()) for task,data in gates.items()}
    report['counts']['label_conflict_groups_by_task']={task:data['conflict_groups'] for task,data in gates.items()}
    report['counts']['attribute_diff_changed_line_reduction']=sum(s['metrics']['diff_changed_lines']['full']-s['metrics']['diff_changed_lines']['lite'] for s in samples)
    out=Path(out);out.mkdir(parents=True,exist_ok=True);write_json(out/'report.json',report)
    (out/'samples.jsonl').write_text(''.join(json.dumps(s,ensure_ascii=False)+'\n' for s in samples))
    return report
