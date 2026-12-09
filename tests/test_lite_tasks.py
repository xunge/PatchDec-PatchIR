import json
from pathlib import Path
from patchdec_pipeline.task_data import convert

def row(sid, pir, c='-old\n+new\n', asm='before'):
    return dict(sample_id=sid, project='p',patch_id=sid,optimization='O1',assembly_normalized_before=asm,assembly_normalized_after='after',patchir_diff=pir,source_normalized_diff=c)

def dataset(tmp_path, rows):
    p=tmp_path/'input';p.mkdir()
    for split in ('train','validation','test'):
        (p/(split+'.jsonl')).write_text(''.join(json.dumps(r)+'\n' for r in rows) if split=='train' else '')
    return p

def test_five_tasks_and_empty_patch_gate(tmp_path):
    source=dataset(tmp_path,[row('1',' same\n')])
    m=convert(source,tmp_path/'out',tasks='all')
    assert len(m['tasks'])==5
    assert m['tasks']['asm_to_c']['rows']==1
    assert all(m['tasks'][t]['rows']==0 for t in m['tasks'] if t!='asm_to_c')

def test_conflict_quarantines_whole_input_and_dedup_uses_task(tmp_path):
    source=dataset(tmp_path,[row('1','-x\n+y\n'),row('2','-x\n+y\n',c='-x\n+z\n')])
    m=convert(source,tmp_path/'out',True,tasks='all')
    assert m['tasks']['asm_to_c']['rows']==0
    assert m['tasks']['asm_to_patchir']['rows']==1
    assert m['tasks']['patchir_to_c']['quarantined_rows']==2

def test_llvm_auxiliary_rejects_minimal_without_original_proof(tmp_path):
    import pytest
    source=dataset(tmp_path,[row('1','-x\n+y\n')])
    with pytest.raises(ValueError): convert(source,tmp_path/'out',llvm_cache=source)
    assert not (tmp_path/'out').exists()

def test_llvm_auxiliary_reads_explicit_sqlite_payload_and_quality(tmp_path):
    import sqlite3
    from integration_tests.test_integration import fixture
    source=dataset(tmp_path,[row('a','-x\n+y\n')])
    cache=tmp_path/'index.db';db=sqlite3.connect(cache)
    db.execute('create table rows(payload text, result text)')
    upstream=fixture('a');upstream['sample_id']='a'
    # Keep upstream provenance tied to the actual task input.
    source_row=row('a','-x\n+y\n');source_row['assembly_normalized_before']=upstream['assembly_normalized_before'];source_row['assembly_normalized_after']=upstream['assembly_normalized_after']
    (source/'train.jsonl').write_text(json.dumps(source_row)+'\n')
    quality=dict(eligible=True,flags=[],engine_llvm_major=18,original_modules_verified=True,native_full_modules_verified=True)
    db.execute('insert into rows values(?,?)',(json.dumps(upstream),json.dumps({'patchir_quality':quality})));db.commit();db.close()
    m=convert(source,tmp_path/'out',llvm_cache=cache)
    assert m['tasks']['asm_to_llvm']['rows']==1
    label=json.loads((tmp_path/'out/asm_to_llvm/train.jsonl').read_text())['output']
    assert label==upstream['llvm_ir_normalized_diff']

def test_empty_label_still_participates_in_whole_input_conflict(tmp_path):
    source=dataset(tmp_path,[row('1',' same\n'),row('2','-x\n+y\n')])
    m=convert(source,tmp_path/'out',tasks='all')
    assert m['tasks']['asm_to_patchir']['rows']==0
    assert m['tasks']['asm_to_patchir']['quarantined_rows']==2
    assert m['tasks']['asm_to_c']['rows']==2

def test_llvm_auxiliary_ignores_unselected_rejected_cache_rows(tmp_path):
    import sqlite3
    from integration_tests.test_integration import fixture
    upstream=fixture('a');upstream['sample_id']='a'
    r=row('a','-x\n+y\n');r.update({k:upstream[k] for k in ('assembly_normalized_before','assembly_normalized_after')})
    source=dataset(tmp_path,[r]);cache=tmp_path/'cache.sqlite'
    db=sqlite3.connect(cache);db.execute('create table rows(payload text,result text)')
    quality=dict(eligible=True,flags=[],engine_llvm_major=18,original_modules_verified=True,native_full_modules_verified=True)
    db.execute('insert into rows values(?,?)',(json.dumps(upstream),json.dumps({'patchir_quality':quality})))
    db.execute('insert into rows values(?,?)',(json.dumps({'sample_id':'unselected'}),json.dumps({'patchir_quality':{'eligible':False}})))
    db.commit();db.close()
    assert convert(source,tmp_path/'out',llvm_cache=cache)['tasks']['asm_to_llvm']['rows']==1


def test_llvm_auxiliary_ignores_unrelated_rejected_cache_rows(tmp_path):
    import sqlite3
    from integration_tests.test_integration import fixture
    source=dataset(tmp_path,[])
    good=fixture('one')
    r=row('one','-x\n+y\n');r.update(assembly_normalized_before=good['assembly_normalized_before'],assembly_normalized_after=good['assembly_normalized_after'])
    (source/'train.jsonl').write_text(json.dumps(r)+'\n')
    cache=tmp_path/'cache.sqlite';db=sqlite3.connect(cache)
    db.execute('create table rows(payload text,result text)')
    quality=dict(eligible=True,flags=[],engine_llvm_major=18,original_modules_verified=True,native_full_modules_verified=True)
    db.execute('insert into rows values(?,?)',(json.dumps(good),json.dumps({'patchir_quality':quality})))
    db.execute('insert into rows values(?,?)',(json.dumps({'sample_id':'unrelated'}),json.dumps({'patchir_quality':{'eligible':False}})))
    db.commit();db.close()
    assert convert(source,tmp_path/'sft',llvm_cache=cache)['tasks']['asm_to_llvm']['rows']==1
