"""Export immutable datasets and matched-cohort SFT experiments."""
import json
import shutil
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from contextlib import ExitStack
from .common import SIDES,SPLITS,digest,write_json,roundtrip,changed
from .store import report
from .progress import emit

TASKS={
 'asm_to_c':'Recover the complete normalized C source patch from the two assembly functions. Output a full-context diff with space, + and - prefixes.',
 'asm_to_llvm_diff':'Recover the complete baseline LLVM IR patch from the two assembly functions. Output a full-context diff.',
 'asm_to_patchir':'Recover the complete PatchIR patch from the two assembly functions. Output a full-context diff.',
 'llvm_diff_to_c':'Recover the complete normalized C source patch from the baseline LLVM IR patch. Output a full-context diff.',
 'patchir_to_c':'Recover the complete normalized C source patch from the PatchIR patch. Output a full-context diff.',
 'asm_to_patchir_and_c':'Recover the PatchIR patch and complete normalized C source patch from the two assembly functions. Use the requested section markers.',
 'asm_to_llvm_and_c':'Recover the baseline LLVM IR patch and complete normalized C source patch from the two assembly functions. Use the requested section markers.',
}

def asm_input(r):
    return 'Before assembly:\n'+r['assembly_normalized_before']+'\nAfter assembly:\n'+r['assembly_normalized_after']

def example(r,task):
    asm=asm_input(r);c=r['source_canonical_diff'];ir=r['llvm_ir_normalized_diff'];pir=r.get('patchir_diff','')
    inputs={'llvm_diff_to_c':ir,'patchir_to_c':pir}
    outputs={'asm_to_c':c,'asm_to_llvm_diff':ir,'asm_to_patchir':pir,'llvm_diff_to_c':c,'patchir_to_c':c,
             'asm_to_patchir_and_c':'[PATCHIR]\n'+pir+'[C_PATCH]\n'+c,
             'asm_to_llvm_and_c':'[LLVM_IR_PATCH]\n'+ir+'[C_PATCH]\n'+c}
    return {'instruction':TASKS[task],'input':inputs.get(task,asm),'output':outputs[task],
            'sample_id':r['sample_id'],'project':r['project'],'patch_id':r['patch_id'],'optimization':r['optimization']}


def prepare_cohort(db):
    # All candidate IR rows are considered together, including all splits.
    # Do not conflate equal IR with program equivalence. Exclude both sides
    # of one-to-many IR->C mappings and same task input across splits.
    db.executescript('''DROP TABLE IF EXISTS task_keys;DROP TABLE IF EXISTS ir_blocks;
        CREATE TABLE task_keys(sid TEXT,task TEXT,input_hash TEXT,label_hash TEXT,split TEXT);
        CREATE INDEX task_lookup ON task_keys(task,input_hash);
        CREATE TABLE ir_blocks(sid TEXT,reason TEXT,PRIMARY KEY(sid,reason));''')
    completed=0;total=db.execute("SELECT COUNT(*) FROM rows WHERE status='ok'").fetchone()[0]
    emit('cohort-filter',0,total)
    with db:
        for sid,split,payload,result in db.execute("SELECT sid,split,payload,result FROM rows WHERE status='ok'"):
            completed+=1;emit('cohort-filter',completed,total)
            r=json.loads(payload);r.update(json.loads(result))
            q=r['patchir_quality']
            if not q['eligible']:
                db.executemany('INSERT OR IGNORE INTO ir_blocks VALUES(?,?)',[(sid,x) for x in q['flags']]);continue
            if not changed(r['llvm_ir_normalized_diff']):
                db.execute('INSERT OR IGNORE INTO ir_blocks VALUES(?,?)',(sid,'empty_baseline_ir_patch'));continue
            for task in TASKS:
                ex=example(r,task)
                db.execute('INSERT INTO task_keys VALUES(?,?,?,?,?)',(sid,task,digest([ex['instruction'],ex['input']]),digest(ex['output']),split))
        for condition,reason in [('COUNT(DISTINCT label_hash)>1','conflicting_task_labels'),('COUNT(DISTINCT split)>1','task_input_cross_split')]:
            db.execute(f'''INSERT OR IGNORE INTO ir_blocks SELECT DISTINCT k.sid,?||':'||k.task FROM task_keys k JOIN
                (SELECT task,input_hash FROM task_keys GROUP BY task,input_hash HAVING {condition}) b
                ON k.task=b.task AND k.input_hash=b.input_hash''',(reason,))


def publish(db,out):
    if db.execute("SELECT COUNT(*) FROM rows WHERE selected=1 AND status='pending'").fetchone()[0]:raise ValueError('augmentation incomplete; resume first')
    out=Path(out).resolve();out.parent.mkdir(parents=True,exist_ok=True)
    if out.exists():raise FileExistsError(out)
    prepare_cohort(db)
    stage=Path(tempfile.mkdtemp(prefix=out.name+'.tmp-',dir=out.parent));counts=defaultdict(Counter);pair_counts=defaultdict(set)
    sums=Counter();by_opt=defaultdict(Counter);better=Counter()
    try:
        with ExitStack() as stack:
            handles={}
            for name in ('baseline','augmented','common','sft/asm_to_c_all',*(f'sft/{t}' for t in TASKS)):
                directory=stage/name;directory.mkdir(parents=True,exist_ok=True)
                for s in SPLITS:handles[name,s]=stack.enter_context((directory/(s+'.jsonl')).open('w',encoding='utf-8'))
            rejects=stack.enter_context((stage/'quarantine.jsonl').open('w',encoding='utf-8'))
            def emit(group,split,r,key):
                handles[group,split].write(json.dumps(r,ensure_ascii=False)+'\n');counts[group][split]+=1;pair_counts[group].add(key)
            for sid,split,key,payload,status,result,error in db.execute('SELECT sid,split,pair,payload,status,result,error FROM rows ORDER BY split,sid'):
                r=json.loads(payload)
                if status=='pilot_skipped':continue
                if status=='blocked':
                    why=[x[0] for x in db.execute('SELECT reason FROM blocks WHERE sid=? ORDER BY reason',(sid,))]
                    rejects.write(json.dumps({'sample_id':sid,'split':split,'scope':'all_tasks','reasons':why,'row':r},ensure_ascii=False)+'\n');continue
                emit('baseline',split,r,key);emit('sft/asm_to_c_all',split,example(r,'asm_to_c'),key)
                if status=='failed':
                    rejects.write(json.dumps({'sample_id':sid,'split':split,'scope':'ir_only','reasons':[error]},ensure_ascii=False)+'\n');continue
                if status!='ok':raise ValueError('unexpected row status: '+status)
                r.update(json.loads(result));q=r['patchir_quality'];roundtrip(r['patchir_diff'],r['patchir_before'],r['patchir_after'])
                emit('augmented',split,r,key)
                reasons=[x[0] for x in db.execute('SELECT reason FROM ir_blocks WHERE sid=? ORDER BY reason',(sid,))]
                if reasons:
                    rejects.write(json.dumps({'sample_id':sid,'split':split,'scope':'matched_cohort','reasons':reasons},ensure_ascii=False)+'\n');continue
                emit('common',split,r,key)
                for task in TASKS:emit('sft/'+task,split,example(r,task),key)
                v=q['baseline_changed_lines'];w=q['patchir_changed_lines'];u=q['unaligned_view_changed_lines'];opt=r['optimization']
                for k,value in [('baseline_changed_lines',v),('patchir_changed_lines',w),('unaligned_view_changed_lines',u),('rows',1)]:
                    sums[k]+=value;by_opt[opt][k]+=value
                better['reduced' if w<v else 'increased' if w>v else 'equal']+=1
        for group in ('baseline','augmented','common','sft/asm_to_c_all',*(f'sft/{t}' for t in TASKS)):
            write_json(stage/group/'manifest.json',{'variants':{s:counts[group][s] for s in SPLITS},'unique_pairs':len(pair_counts[group]),'group':group})
        metrics={'same_sample_common':dict(sums),'by_optimization':{k:dict(v) for k,v in by_opt.items()},'direction':dict(better),
                 'weighted_reduction_vs_baseline':1-sums['patchir_changed_lines']/sums['baseline_changed_lines'] if sums['baseline_changed_lines'] else None,
                 'weighted_reduction_alignment_only':1-sums['patchir_changed_lines']/sums['unaligned_view_changed_lines'] if sums['unaligned_view_changed_lines'] else None,
                 'note':'Different IR representations/LLVM versions/passes; baseline reduction is not semantic equivalence. Alignment-only uses same renderer.'}
        write_json(stage/'manifest.json',{'version':'patchdec-patchir-1.0','cohorts':{k:{'variants':dict(v),'pairs':len(pair_counts[k])} for k,v in counts.items()},
            'index':report(db),'ir_quarantine_reasons':dict(db.execute('SELECT reason,COUNT(*) FROM ir_blocks GROUP BY reason')),
            'comparison':metrics,'run_spec':json.loads(db.execute("SELECT value FROM meta WHERE key='spec'").fetchone()[0]),
            'semantics':'Only exact text/identity checks; no general equivalence or clone detection. Existing splits preserved.'})
        # LLaMA-Factory dataset registry points to train file only.
        write_json(stage/'sft'/'dataset_info.json',{task:{'file_name':task+'/train.jsonl','formatting':'alpaca','columns':{'prompt':'instruction','query':'input','response':'output'}} for task in ('asm_to_c_all',*TASKS)})
        stage.rename(out)
        return json.loads((out/'manifest.json').read_text())
    finally:
        if stage.exists():shutil.rmtree(stage)
