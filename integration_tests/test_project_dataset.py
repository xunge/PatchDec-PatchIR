import json
from pathlib import Path
import sqlite3
import subprocess
from unittest.mock import patch

import pytest

from patchdec_pipeline.common import full_diff
from patchdec_pipeline.minimal import IDENTITY, CONTENT
from patchdec_pipeline.project_dataset import project_dataset, audit_projected_dataset


def row(sid='one', before=None, after=None, c='new', asm='a'):
    before = before or 'define internal i32 @func0() {\nr0:\n  ret i32 1\n}\n'
    after = after or 'define i32 @func0() {\nr0:\n  ret i32 1\n}\n'
    r = {k: 'x' for k in IDENTITY + CONTENT}
    r.update(sample_id=sid, optimization='O0', source_normalized_before='old\n', source_normalized_after=c+'\n',
             source_normalized_diff=full_diff('old\n',c+'\n'), assembly_normalized_before=asm,
             assembly_normalized_after=asm+'new', patchir_before=before, patchir_after=after,
             patchir_diff=full_diff(before,after))
    return r


def source(tmp_path, rows):
    p = tmp_path / 'full'; p.mkdir()
    for s in ('train','validation','test'):
        (p/(s+'.jsonl')).write_text(''.join(json.dumps(r)+'\n' for r in rows) if s=='train' else '')
    (p/'manifest.json').write_text(json.dumps({'version':'test-full','split_seed':42}))
    return p


def test_offline_empty_preserved_task_independent_and_immutable(tmp_path):
    full=source(tmp_path,[row()]); original=(full/'train.jsonl').read_bytes()
    with patch.object(subprocess,'run',side_effect=AssertionError('native forbidden')), patch.object(subprocess,'Popen',side_effect=AssertionError('native forbidden')):
        manifest=project_dataset(full,tmp_path/'lite',jobs=2,batch_size=1,progress=False)
    result=json.loads((tmp_path/'lite/train.jsonl').read_text())
    assert set(result)==set(IDENTITY+CONTENT)
    assert result['patchir_before']==result['patchir_after']
    assert manifest['variants']['train']==1
    assert manifest['task_reports']['asm_to_c']['common_eligible_rows']==1
    assert manifest['task_reports']['asm_to_patchir']['common_eligible_rows']==0
    assert manifest['split_seed']==42
    assert (full/'train.jsonl').read_bytes()==original
    assert not audit_projected_dataset(tmp_path/'lite',full)['issues']


def test_failures_recorded_and_resume_identity(tmp_path):
    full=source(tmp_path,[row()]); path=full/'train.jsonl'
    path.write_text(path.read_text()+'not-json\n'+json.dumps({'sample_id':'broken'})+'\n')
    work=tmp_path/'work'
    # Interrupt publication after journal has durably recorded all work.
    with patch('patchdec_pipeline.project_dataset._publish',side_effect=RuntimeError('interrupted')):
        with pytest.raises(RuntimeError,match='interrupted'):
            project_dataset(full,tmp_path/'lite',progress=False,work_root=work)
    assert not (tmp_path/'lite').exists()
    manifest=project_dataset(full,tmp_path/'lite',progress=False,work_root=work,resume=True)
    assert manifest['projection_failures']==2
    assert len((tmp_path/'lite/failures.jsonl').read_text().splitlines())==2
    path.write_text(path.read_text()+'{}\n')
    with pytest.raises(ValueError,match='identity mismatch'):
        project_dataset(full,tmp_path/'other',progress=False,work_root=work,resume=True)


def test_conflicts_quarantined_per_task(tmp_path):
    before='define i32 @func0() {\nr0:\n  ret i32 1\n}\n'
    after='define i32 @func0() {\nr0:\n  ret i32 2\n}\n'
    full=source(tmp_path,[row('one',before,after,'new','same'),row('two',before,after,'different','same')])
    m=project_dataset(full,tmp_path/'lite',progress=False)
    assert m['variants']['train']==2
    assert m['task_reports']['asm_to_patchir']['common_eligible_rows']==1
    assert m['task_reports']['patchir_to_c']['common_eligible_rows']==0
    assert m['task_reports']['asm_to_c']['common_eligible_rows']==0


def test_single_file_projection_failure_and_idempotence(tmp_path):
    p=tmp_path/'input.jsonl'
    bad=row('bad',before='define i32 @bad(\n',after='define i32 @bad(\n')
    p.write_text(json.dumps(row())+'\n'+json.dumps(bad)+'\n')
    m=project_dataset(p,tmp_path/'lite',progress=False)
    assert m['projection_failures']==1
    assert m['variants']=={'train':1,'validation':0,'test':0}
    # Existing archive contains an empty Full-context patch, accepted as a projection input.
    project_dataset(tmp_path/'lite',tmp_path/'again',progress=False)
    assert (tmp_path/'again/train.jsonl').read_bytes()==(tmp_path/'lite/train.jsonl').read_bytes()


def test_crosssplit_reports_and_audit_detects_tampering(tmp_path):
    before='define i32 @func0() {\nr0:\n  ret i32 1\n}\n'
    after='define i32 @func0() {\nr0:\n  ret i32 2\n}\n'
    full=source(tmp_path,[row('one',before,after)])
    (full/'test.jsonl').write_text(json.dumps(row('two',before,after))+'\n')
    m=project_dataset(full,tmp_path/'lite',progress=False)
    assert m['variants']['train']==1 and m['variants']['test']==1
    assert m['task_reports']['asm_to_patchir']['common_eligible_rows']==0
    assert any('cross_split' in reason for reason in m['task_reports']['asm_to_patchir']['reasons'])
    p=tmp_path/'lite/train.jsonl'
    value=json.loads(p.read_text()); value['source_before']='tampered'
    p.write_text(json.dumps(value)+'\n')
    report=audit_projected_dataset(tmp_path/'lite',full)
    assert any('non-PatchIR field changed' in r['error'] for r in report['issues'])


def test_native_manifest_rejected_and_common_dedup_each_profile(tmp_path):
    full=source(tmp_path,[row()])
    (full/'manifest.json').write_text(json.dumps({'provenance':{'view':'native'}}))
    with pytest.raises(ValueError,match='model'):
        project_dataset(full,tmp_path/'no-native',progress=False)
    a='define internal i32 @func0() {\nr0:\n  ret i32 1\n}\n'
    b=a.replace('1','2')
    r1=row('one',a,b,asm='one')
    r2=row('two',a.replace('internal ','private '),b.replace('internal ','private '),asm='two')
    (full/'manifest.json').write_text('{}')
    (full/'train.jsonl').write_text(json.dumps(r1)+'\n'+json.dumps(r2)+'\n')
    m=project_dataset(full,tmp_path/'lite',progress=False)
    # Both actual Lite inputs+labels identical; paired representatives match.
    assert m['task_reports']['patchir_to_c']['common_eligible_rows']==1


def test_projection_failure_retains_direct_baseline(tmp_path):
    before='define i32 @f(\n) {\nr0:\n  ret i32 1\n}\n'
    full=source(tmp_path,[row('unsupported',before,before.replace('i32 1','i32 2'))])
    m=project_dataset(full,tmp_path/'lite',progress=False)
    assert m['variants']['train']==0
    direct=tmp_path/'lite/direct/asm_to_c/train.jsonl'
    assert json.loads(direct.read_text())['sample_id']=='unsupported'
