import json
from pathlib import Path
from unittest.mock import patch
import pytest
from integration_tests.test_project_dataset import row,source
from patchdec_pipeline.lite_v2_dataset import project_dataset_v2,audit_v2


def test_v2_independent_immutable_and_resume(tmp_path):
    a='define internal i32 @func0() {\nr0:\n  %v = add nuw i32 1, 2\n  ret i32 %v\n}\n'
    full=source(tmp_path,[row('one',a,a.replace('nuw ',''))]);out=tmp_path/'v2'
    original=(full/'train.jsonl').read_bytes()
    with patch('patchdec_pipeline.lite_v2_dataset._publish',side_effect=RuntimeError('interrupted')):
        with pytest.raises(RuntimeError):project_dataset_v2(full,out,['abstract-arithmetic-flags'],progress=False)
    m=project_dataset_v2(full,out,['abstract-arithmetic-flags'],resume=True,progress=False)
    assert m['patchir_profile']=='lite-v2' and m['observability']['empty_lite_diff']==1
    assert m['parameters']['abstract-arithmetic-flags']['zext']==['nneg']
    assert 'normalize-address-expressions' in m['disabled_rules']
    assert (full/'train.jsonl').read_bytes()==original
    assert not audit_v2(out,full)['issues']
    assert json.loads((out/'direct/asm_to_c/train.jsonl').read_text())['sample_id']=='one'
    with pytest.raises(ValueError,match='identity'):
        project_dataset_v2(full,tmp_path/'other',[],resume=True,work_root=tmp_path/'v2.projection-work',progress=False)


def test_missing_context_keeps_gep_and_records_reason(tmp_path):
    a='define ptr @func0(ptr %a0) {\nr0:\n  %v = getelementptr i8, ptr %a0, i64 1\n  ret ptr %v\n}\n'
    full=source(tmp_path,[row('one',a,a.replace('i64 1','i64 2'))]);out=tmp_path/'v2'
    m=project_dataset_v2(full,out,['normalize-address-expressions'],progress=False)
    r=json.loads((out/'train.jsonl').read_text())
    assert r['patchir_before']==a and m['projection_failures']==0
    assert 'missing' in (out/'projection_quality.jsonl').read_text()
    (out/'train.jsonl').write_text((out/'train.jsonl').read_text().replace('i64 1','i64 3'))
    assert audit_v2(out,full)['issues']
