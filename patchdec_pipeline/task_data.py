"""Immutable minimal dataset -> task SFT; exact task inputs, optional dedup.

ASM input is compact JSON of the COMPLETE normalized before/after pair. PatchIR
input is the COMPLETE full-context PatchIR diff. Labels are supplied canonical C
or PatchIR diffs verbatim. No truncation, whitespace folding, or source rewriting.
"""
from collections import defaultdict
import json
from pathlib import Path
import shutil
import tempfile
from .common import SPLITS, dump, digest, file_sha, write_json, changed

TASKS = {'asm_to_c': ('asm', 'source_normalized_diff'),
         'asm_to_patchir': ('asm', 'patchir_diff'),
         'patchir_to_c': ('patchir_diff', 'source_normalized_diff'),
         'asm_and_patchir_to_c': ('asm_and_patchir', 'source_normalized_diff'),
         'asm_to_patchir_and_c': ('asm', 'patchir_and_c')}
DEFAULT_TASKS = ('asm_to_c', 'asm_to_patchir', 'patchir_to_c')

def task_value(row, kind):
    asm=[row['assembly_normalized_before'],row['assembly_normalized_after']]
    if kind=='asm': return dump(asm)
    if kind=='asm_and_patchir': return dump({'assembly':asm,'patchir_diff':row['patchir_diff']})
    if kind=='patchir_and_c': return dump({'patchir_diff':row['patchir_diff'],'source_normalized_diff':row['source_normalized_diff']})
    return row[kind]

def empty_patchir(text):
    # Historical task fixtures may be opaque strings; only interpret valid patch protocol.
    return not text or (all(line and line[0] in ' +-' for line in text.splitlines()) and not changed(text))

def task_quality(rows):
    """Per-task gates for (split, line, row) records; retains unrelated direct tasks."""
    result={}
    for task,(kind,label_key) in TASKS.items():
        groups=defaultdict(list); rejected={}
        for split,n,row in rows:
            sid=row['sample_id']
            if task!='asm_to_c' and empty_patchir(row['patchir_diff']):
                rejected[sid]=['empty_patchir_diff']
            groups[task_value(row,kind)].append((split,n,row,task_value(row,label_key)))
        conflict_groups=0;cross_split_groups=0
        for value,members in groups.items():
            reasons=[]
            if len({m[0] for m in members})>1: reasons.append('same_input_cross_split')
            if len({m[3] for m in members})>1: reasons.append('same_input_conflicting_labels')
            conflict_groups+=('same_input_conflicting_labels' in reasons)
            cross_split_groups+=('same_input_cross_split' in reasons)
            if reasons:
                for m in members: rejected.setdefault(m[2]['sample_id'],[]).extend(reasons)
        result[task]={'conflict_groups':conflict_groups,'cross_split_groups':cross_split_groups,'eligible_sample_ids':sorted({r['sample_id'] for _,_,r in rows}-set(rejected)), 'rejected':rejected}
    return result


def convert(source, output, deduplicate=False, tasks=None, llvm_cache=None):
    source=Path(source).resolve();output=Path(output).resolve()
    if output==source or source in output.parents:
        raise ValueError('output must be outside immutable input directory')
    if output.exists():raise FileExistsError(output)
    paths={s:source/(s+'.jsonl') for s in SPLITS}
    hashes={s:file_sha(p) for s,p in paths.items()}
    rows=[]
    for split,path in paths.items():
        for n,line in enumerate(path.read_text(encoding='utf-8').splitlines(),1):
            if line.strip():rows.append((split,n,json.loads(line)))
    selected=list(TASKS) if tasks=='all' else list(tasks or DEFAULT_TASKS)
    if any(t not in TASKS for t in selected): raise ValueError('unknown task')
    gates=task_quality(rows)
    output.parent.mkdir(parents=True,exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix=output.name+'.tmp-',dir=output.parent))
    source_manifest=source/'manifest.json'
    source_meta=json.loads(source_manifest.read_text()) if source_manifest.exists() else {}
    manifest={'patchir_profile':source_meta.get('patchir_profile','full'),'schema':'patchdec-task-sft-v1','deduplicate':bool(deduplicate),
              'inputs':hashes,'input_encoding':{'asm':'JSON array of full normalized before/after strings',
              'patchir':'complete full-context PatchIR diff'},'tasks':{}}
    try:
        for task in selected:
            input_kind,label_key=TASKS[task]
            groups=defaultdict(list)
            empty_rejected=[]
            for split,n,row in rows:
                if task!='asm_to_c' and empty_patchir(row['patchir_diff']):
                    empty_rejected.append({'sample_id':row['sample_id'],'reason':'empty_patchir_diff'})
                value=task_value(row,input_kind)
                label=task_value(row,label_key)
                if not isinstance(value,str) or not isinstance(label,str) or ((not value or not label) and not (task!='asm_to_c' and empty_patchir(row['patchir_diff']))):
                    raise ValueError('empty or invalid task input/label')
                groups[value].append((split,n,row,label))
            directory=stage/task;directory.mkdir(); emitted={s:[] for s in SPLITS};provenance=[];quarantine=[]
            for value,members in sorted(groups.items()):
                members.sort(key=lambda m:(m[2]['sample_id'],m[0],m[1]))
                reasons=[]
                if len({m[0] for m in members})>1:reasons.append('same_input_cross_split')
                if len({m[3] for m in members})>1:reasons.append('same_input_conflicting_labels')
                refs=[{'sample_id':m[2]['sample_id'],'split':m[0],'line':m[1],
                       'project':m[2].get('project'),'patch_id':m[2].get('patch_id'),
                       'optimization':m[2].get('optimization'),'label_hash':digest(m[3])} for m in members]
                if reasons:
                    quarantine.append({'input_hash':digest(value),'reasons':reasons,'members':refs});continue
                eligible=[m for m in members if task=='asm_to_c' or not empty_patchir(m[2]['patchir_diff'])]
                if not eligible: continue
                chosen=eligible[:1] if deduplicate else eligible
                for split,n,row,label in chosen:
                    emitted[split].append({'sample_id':row['sample_id'],'input':value,'output':label})
                provenance.append({'input_hash':digest(value),'label_hash':digest(members[0][3]),
                                   'representatives':[m[2]['sample_id'] for m in chosen],'members':refs})
            for split,records in emitted.items():
                records.sort(key=lambda r:(r['sample_id'],r['input'],r['output']))
                (directory/(split+'.jsonl')).write_text(''.join(dump(r)+'\n' for r in records),encoding='utf-8')
            write_json(directory/'gates.json',gates[task]);write_json(directory/'empty_patchir.json',empty_rejected);write_json(directory/'provenance.json',provenance);write_json(directory/'quarantine.json',quarantine)
            manifest['tasks'][task]={'rows':sum(map(len,emitted.values())),
                'empty_patchir_rows':len(empty_rejected),'unique_inputs':len(groups),'eligible_unique_inputs':len(provenance),
                'quarantined_rows':sum(len(q['members']) for q in quarantine),
                'splits':{s:len(r) for s,r in emitted.items()}}
        if hashes!={s:file_sha(p) for s,p in paths.items()}:raise ValueError('input changed during conversion')
        manifest['experiments']={'direct':['asm_to_c'],'patchir_auxiliary':['asm_to_c','asm_to_patchir'],'cascaded':['asm_to_patchir','patchir_to_c'],'joint':['asm_to_patchir_and_c'],'conditioned':['asm_and_patchir_to_c']}
        profile=manifest['patchir_profile']
        manifest['experiments']['patchir_'+profile+'_auxiliary']=['asm_to_c','asm_to_patchir']
        manifest['experiments']={k:v for k,v in manifest['experiments'].items() if all(t in manifest['tasks'] for t in v)}
        manifest['auxiliary_inference']='generate C patch directly'
        if llvm_cache is not None: _export_llvm_auxiliary(llvm_cache,rows,stage,manifest,deduplicate)
        write_json(stage/'manifest.json',manifest);stage.rename(output)
        return manifest
    finally:
        if stage.exists():shutil.rmtree(stage)


def _export_llvm_auxiliary(cache, rows, stage, manifest, deduplicate):
    """LLVM auxiliary labels require upstream LLVM18 quality evidence, never minimal PIR."""
    cache=Path(cache).resolve()
    def cache_records():
        candidates=sorted(cache.rglob('*.jsonl'))+sorted(cache.rglob('*.db'))+sorted(cache.rglob('*.sqlite')) if cache.is_dir() else [cache]
        for path in candidates:
            with path.open('rb') as stream: is_sqlite=stream.read(16)==b'SQLite format 3\x00'
            if is_sqlite:
                import sqlite3
                db=sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)
                try:
                    for payload,result in db.execute('SELECT payload,result FROM rows WHERE result IS NOT NULL'):
                        record=json.loads(payload);record.update(json.loads(result));yield record
                finally: db.close()
            else:
                for line in path.read_text().splitlines():
                    if line.strip(): yield json.loads(line)
    labels={}; provenance={};requested={row['sample_id'] for _,_,row in rows}
    for record in cache_records():
        if record.get('sample_id') not in requested:continue
        from .common import validate_row
        validate_row(record,record.get('split'))
        quality=record.get('patchir_quality',{})
        if not quality.get('eligible') or quality.get('flags'): raise ValueError('LLVM cache requires original PatchIR quality evidence')
        if quality.get('engine_llvm_major')!=18 or not quality.get('original_modules_verified') or not quality.get('native_full_modules_verified'): raise ValueError('LLVM cache requires verified LLVM18 proof')
        sid=record['sample_id'];label=record['llvm_ir_normalized_diff']
        if sid in labels and labels[sid]!=label: raise ValueError('conflicting LLVM cache labels')
        labels[sid]=label;provenance[sid]=record
    groups=defaultdict(list)
    for split,n,row in rows:
        if row['sample_id'] not in labels: raise ValueError('LLVM cache missing sample '+row['sample_id'])
        if task_value(row,'asm')!=task_value(provenance[row['sample_id']],'asm'): raise ValueError('LLVM cache assembly identity mismatch')
        groups[task_value(row,'asm')].append((split,row,labels[row['sample_id']]))
    directory=stage/'asm_to_llvm';directory.mkdir(); emitted={s:[] for s in SPLITS};quarantine=[]
    for value,members in sorted(groups.items()):
        members.sort(key=lambda m:(m[1]['sample_id'],m[0]))
        if len({m[0] for m in members})>1 or len({m[2] for m in members})>1:
            quarantine.append({'input_hash':digest(value),'sample_ids':[m[1]['sample_id'] for m in members]});continue
        for split,row,label in (members[:1] if deduplicate else members):
            emitted[split].append({'sample_id':row['sample_id'],'input':value,'output':label})
    for split,records in emitted.items():
        (directory/(split+'.jsonl')).write_text(''.join(dump(r)+'\n' for r in records))
    write_json(directory/'quarantine.json',quarantine)
    manifest['tasks']['asm_to_llvm']={'rows':sum(map(len,emitted.values())),'cache':str(cache)}
    if 'asm_to_c' in manifest['tasks']:
        manifest['experiments']['llvm_auxiliary']=['asm_to_c','asm_to_llvm']
    manifest['llvm_auxiliary_validation_scope']='LLVM18 engine verified original and native modules; historical capture LLVM version is separate; no Lite executable equivalence claim'
