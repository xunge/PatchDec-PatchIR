import json
from pathlib import Path
import pytest
from patchdec_pipeline.compact_dataset import project_dataset_compact,audit_compact
from patchir.compact_address import build_helper
from patchir.lite_v2 import RULES
from patchdec_pipeline.common import file_sha


def test_real33_compact_export(tmp_path):
    full=Path('/home/jiang/projects/patchdec/dataset_cjson_examples_20261208_082429')
    cache=Path('/home/jiang/projects/patchdec/runs/cjson_examples_20261208_082429/global.sqlite')
    if not full.exists() or not cache.exists():pytest.skip('real33 cache unavailable')
    helper=build_helper(tmp_path/'helper');sha=file_sha(full/'train.jsonl')
    m=project_dataset_compact(full,tmp_path/'compact',RULES,work_cache=cache,layout_helper=helper,jobs=4,batch_size=8,progress=False)
    assert m['variants']['train']==33 and m['projection_failures']==0
    assert m['patchir_profile']=='lite-v2-compact-address'
    assert m['address_protocol']['defaults_are_module_verified']
    assert m['address_protocol']['module_layouts']
    assert not audit_compact(tmp_path/'compact',full,work_cache=cache,layout_helper=helper)['issues']
    assert file_sha(full/'train.jsonl')==sha
    rows=[json.loads(l) for l in (tmp_path/'compact/train.jsonl').read_text().splitlines()]
    assert all(len(r)==16 for r in rows)
    assert any('addr.inbounds(' in r['patchir_before'] for r in rows)
    q=json.loads((tmp_path/'compact/projection_quality.jsonl').read_text().splitlines()[0])
    assert q['projection_quality']['success']

from unittest.mock import patch
from integration_tests.test_project_dataset import row,source

def test_v2_independent_immutable_and_resume(tmp_path):
    a='define internal i32 @func0() {\nr0:\n  %v = add nuw i32 1, 2\n  ret i32 %v\n}\n'
    full=source(tmp_path,[row('one',a,a.replace('nuw ',''))]);out=tmp_path/'v2'
    original=(full/'train.jsonl').read_bytes()
    with patch('patchdec_pipeline.compact_dataset._publish',side_effect=RuntimeError('interrupted')):
        with pytest.raises(RuntimeError):project_dataset_compact(full,out,['abstract-arithmetic-flags'],progress=False)
    m=project_dataset_compact(full,out,['abstract-arithmetic-flags'],resume=True,progress=False)
    assert m['patchir_profile']=='lite-v2-compact-address' and m['observability']['empty_lite_diff']==1
    assert m['parameters']['abstract-arithmetic-flags']['zext']==['nneg']
    assert 'normalize-address-expressions' in m['disabled_rules']
    assert (full/'train.jsonl').read_bytes()==original
    assert not audit_compact(out,full)['issues']
    assert json.loads((out/'direct/asm_to_c/train.jsonl').read_text())['sample_id']=='one'
    with pytest.raises(ValueError,match='identity'):
        project_dataset_compact(full,tmp_path/'other',[],resume=True,work_root=tmp_path/'v2.projection-work',progress=False)


def test_missing_context_keeps_gep_and_records_reason(tmp_path):
    a='define ptr @func0(ptr %a0) {\nr0:\n  %v = getelementptr i8, ptr %a0, i64 1\n  ret ptr %v\n}\n'
    full=source(tmp_path,[row('one',a,a.replace('i64 1','i64 2'))]);out=tmp_path/'v2'
    m=project_dataset_compact(full,out,['normalize-address-expressions'],progress=False)
    r=json.loads((out/'train.jsonl').read_text())
    assert r['patchir_before']==a and m['projection_failures']==0
    assert 'missing' in (out/'projection_quality.jsonl').read_text()
    (out/'train.jsonl').write_text((out/'train.jsonl').read_text().replace('i64 1','i64 3'))
    assert audit_compact(out,full)['issues']
