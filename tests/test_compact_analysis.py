import json
from pathlib import Path
import pytest
from patchdec_pipeline.compact_analysis import compare_compact
from patchdec_pipeline.compact_dataset import project_dataset_compact
from integration_tests.test_project_dataset import row,source
from patchir.minimal_diff import minimal_diff


def test_comparison_rejects_post_export_ir_tamper(tmp_path):
    tokenizer=Path('/home/jiang/share/model/Qwen2.5-Coder-14B/tokenizer.json')
    if not tokenizer.exists():pytest.skip('real tokenizer unavailable')
    a='define ptr @func0(ptr %a0) {\nr0:\n  %v = addr.inbounds(%a0, 1)\n  ret ptr %v\n}\n'
    full=source(tmp_path,[row('one',a,a.replace('a0, 1','a0, 2'))]);out=tmp_path/'compact'
    project_dataset_compact(full,out,[],progress=False)
    p=out/'train.jsonl';r=json.loads(p.read_text());r['patchir_before']=r['patchir_before'].replace('a0, 1','a0, 3')
    r['patchir_diff']=minimal_diff(r['patchir_before'],r['patchir_after']);p.write_text(json.dumps(r)+'\n')
    report=compare_compact({'full':full,'v1':full,'v2':full,'compact':out},tokenizer,tmp_path/'report')
    assert report['issues'], 'stale audit must never certify mutated data'
