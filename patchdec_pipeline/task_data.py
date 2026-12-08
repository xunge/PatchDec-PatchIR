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
from .common import SPLITS, dump, digest, file_sha, write_json

TASKS = {'asm_to_c': ('asm', 'source_normalized_diff'),
         'asm_to_patchir': ('asm', 'patchir_diff'),
         'patchir_to_c': ('patchir_diff', 'source_normalized_diff')}


def convert(source, output, deduplicate=False):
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
    output.parent.mkdir(parents=True,exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix=output.name+'.tmp-',dir=output.parent))
    manifest={'schema':'patchdec-task-sft-v1','deduplicate':bool(deduplicate),
              'inputs':hashes,'input_encoding':{'asm':'JSON array of full normalized before/after strings',
              'patchir':'complete full-context PatchIR diff'},'tasks':{}}
    try:
        for task,(input_kind,label_key) in TASKS.items():
            groups=defaultdict(list)
            for split,n,row in rows:
                value=dump([row['assembly_normalized_before'],row['assembly_normalized_after']]) if input_kind=='asm' else row[input_kind]
                label=row[label_key]
                if not isinstance(value,str) or not isinstance(label,str) or not value or not label:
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
                chosen=members[:1] if deduplicate else members
                for split,n,row,label in chosen:
                    emitted[split].append({'sample_id':row['sample_id'],'input':value,'output':label})
                provenance.append({'input_hash':digest(value),'label_hash':digest(members[0][3]),
                                   'representatives':[m[2]['sample_id'] for m in chosen],'members':refs})
            for split,records in emitted.items():
                records.sort(key=lambda r:(r['sample_id'],r['input'],r['output']))
                (directory/(split+'.jsonl')).write_text(''.join(dump(r)+'\n' for r in records),encoding='utf-8')
            write_json(directory/'provenance.json',provenance);write_json(directory/'quarantine.json',quarantine)
            manifest['tasks'][task]={'rows':sum(map(len,emitted.values())),
                'unique_inputs':len(groups),'eligible_unique_inputs':len(provenance),
                'quarantined_rows':sum(len(q['members']) for q in quarantine),
                'splits':{s:len(r) for s,r in emitted.items()}}
        if hashes!={s:file_sha(p) for s,p in paths.items()}:raise ValueError('input changed during conversion')
        write_json(stage/'manifest.json',manifest);stage.rename(output)
        return manifest
    finally:
        if stage.exists():shutil.rmtree(stage)
