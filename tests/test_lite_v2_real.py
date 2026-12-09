"""Read-only real33 regression: no historical C compilation or identity rematching."""
from pathlib import Path
import json
import pytest
from patchir.lite_v2 import RULES
from patchir.lite_v2_address import build_helper
from patchdec_pipeline.lite_v2_dataset import project_dataset_v2
from patchdec_pipeline.common import file_sha


def test_real33_all_rules_with_actual_layout_preserve_frozen_inputs(tmp_path):
    full=Path('/home/jiang/projects/patchdec/dataset_cjson_examples_20261208_082429')
    cache=Path('/home/jiang/projects/patchdec/runs/cjson_examples_20261208_082429/global.sqlite')
    if not cache.exists() or not full.exists():pytest.skip('real33 original artifacts unavailable')
    before=file_sha(full/'train.jsonl');helper=build_helper(tmp_path/'layout')
    m=project_dataset_v2(full,tmp_path/'v2',RULES,work_cache=cache,layout_helper=helper,jobs=4,batch_size=8,progress=False)
    assert m['projection_failures']==0 and m['variants']['train']==33
    assert file_sha(full/'train.jsonl')==before
    assert not json.loads((tmp_path/'v2/audit.json').read_text())['issues']
    for line in (tmp_path/'v2/projection_quality.jsonl').read_text().splitlines():
        q=json.loads(line)['projection_quality']
        assert q['success'] and q['checks']['idempotent']
        assert q['before']['checks']['live_ssa_reference_multiplicity']
        assert q['after']['checks']['live_ssa_reference_multiplicity']
