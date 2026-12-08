"""Revalidate published datasets, split isolation and paired task equality."""
from collections import Counter, defaultdict
from pathlib import Path
import json
from .common import SPLITS,SIDES,digest,roundtrip,changed,pair_id,validate_row,file_sha,project_symbols
from .export import TASKS,example
from patchir.toolchain import run
from patchir.errors import PatchIRError
from patchir.presentation import main_function,model_function_text,function_text


def audit(root, verify_native=False,opt='opt-18',timeout=300):
    root=Path(root);issues=[];counts=Counter();seen={k:{} for k in ('asm_to_c_all',*TASKS)};cohorts={}
    # Keep hashes/identifiers in memory, not full code records.
    for group in ('baseline','augmented','common'):
        g=root/group; m=json.loads((g/'manifest.json').read_text());ids={};pairs=defaultdict(set);signatures=defaultdict(set);endpoints=defaultdict(set);groups=defaultdict(set);observed=Counter()
        for split in SPLITS:
            with (g/(split+'.jsonl')).open(encoding='utf-8') as f:
                for line in f:
                    r=json.loads(line);sid=r['sample_id'];observed[split]+=1
                    try:
                        validate_row(r,split)
                        if sid in ids:raise ValueError('duplicate sample_id')
                        ids[sid]=split;pairs[pair_id(r)].add(split);groups[digest([r['project'],r['patch_id']])].add(split)
                        for side in SIDES:endpoints[digest(r['source_'+side].strip())].add(split)
                        signatures[digest([r['assembly_normalized_before'],r['assembly_normalized_after']])].add((split,digest(r['source_canonical_diff'])))
                        if group!='baseline':
                            q=r['patchir_quality']
                            if not q['native_full_modules_verified'] or not q['original_modules_verified'] or not q['diff_roundtrip']:raise ValueError('IR verification record missing')
                            roundtrip(r['patchir_diff'],r['patchir_before'],r['patchir_after'])
                            roundtrip(r['patchir_native_diff'],r['patchir_native_before'],r['patchir_native_after'])
                            if q['patchir_changed_lines']!=changed(r['patchir_diff']):raise ValueError('PatchIR changed-line mismatch')
                            for side in SIDES:
                                # Evidence refers to exact historical module bytes.
                                evidence=q['input_modules'][side]
                                if evidence['sha256']!=r['normalization_context_used'][side]['ir_sha256']:raise ValueError('IR provenance mismatch')
                                if verify_native and group=='augmented':
                                    if file_sha(evidence['path'])!=evidence['sha256']:raise ValueError('original module changed')
                                    run([opt,'-passes=verify','-disable-output',evidence['path']],timeout=timeout)
                                    native=Path(q['audit_directory'])/(side+'.pir')
                                    if file_sha(native)!=q['native_module_sha256'][side]:raise ValueError('native module hash mismatch')
                                    run([opt,'-passes=verify','-disable-output',native],timeout=timeout)
                                    counts['native_modules_reverified']+=1
                            if verify_native and group=='augmented':
                                funcs=[main_function(json.loads((Path(q['audit_directory'])/(side+'.pir.json')).read_text()),r['function_name']) for side in SIDES]
                                renderer=model_function_text if q['view']=='model' else function_text
                                x,y,_=project_symbols(*(renderer(f) for f in funcs),r)
                                if (x,y)!=(r['patchir_before'],r['patchir_after']):raise ValueError('audit projection differs')
                            if group=='common' and (not q['eligible'] or not changed(r['patchir_diff'])):raise ValueError('ineligible common row')
                        if group in ('baseline','common'):
                            for task in (('asm_to_c_all',) if group=='baseline' else TASKS):
                                e=example(r,'asm_to_c' if task=='asm_to_c_all' else task)
                                seen[task][sid]=(split,digest(e))
                    except (KeyError,ValueError,TypeError,OSError,RuntimeError,PatchIRError) as e:issues.append({'group':group,'sample_id':sid,'error':str(e)})
        if any(observed[s]!=m['variants'].get(s,0) for s in SPLITS):issues.append({'group':group,'error':'manifest row count mismatch'})
        if len(pairs)!=m['unique_pairs']:issues.append({'group':group,'error':'manifest pair count mismatch'})
        for name,table in [('pair',pairs),('patch_group',groups),('raw_endpoint',endpoints)]:
            n=sum(len(s)>1 for s in table.values())
            if n:issues.append({'group':group,'error':name+' cross split','count':n})
        n=sum(len(s)>1 for s in signatures.values())
        if n:issues.append({'group':group,'error':'assembly conflict or cross split','count':n})
        cohorts[group]=ids;counts[group+'_rows']=sum(observed.values())
    if not all(cohorts['baseline'].get(s)==v for s,v in cohorts['augmented'].items()) or not all(cohorts['augmented'].get(s)==v for s,v in cohorts['common'].items()):issues.append({'error':'cohort nesting mismatch'})
    for task,expected in seen.items():
        found=set();keys=defaultdict(set);g=root/'sft'/task
        for split in SPLITS:
            with (g/(split+'.jsonl')).open(encoding='utf-8') as f:
                for line in f:
                    r=json.loads(line);sid=r['sample_id']
                    if sid in found or expected.get(sid)!=(split,digest(r)):issues.append({'task':task,'sample_id':sid,'error':'SFT record mismatch or duplicate'})
                    found.add(sid);keys[digest([r['instruction'],r['input']])].add((split,digest(r['output'])))
        if found!=set(expected):issues.append({'task':task,'error':'SFT sample set mismatch'})
        if any(len(x)>1 for x in keys.values()):issues.append({'task':task,'error':'SFT input conflict or cross split'})
        counts[task+'_rows']=len(found)
    return {'counts':dict(counts),'issues':issues,'scope':'exact text, preserved splits, diff roundtrip, provenance records; native verifier rerun only if requested with retained audit files'}
