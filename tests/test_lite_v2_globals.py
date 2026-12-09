from pathlib import Path
import json
import subprocess
import pytest
from patchir.lite_v2_address import build_helper
from patchdec_pipeline.lite_v2_globals import audit_global_references
from patchdec_pipeline.common import file_sha


def test_global_layout_and_real_print_o1_binary_only_evidence(tmp_path):
    helper=build_helper(tmp_path/'layout')
    module=tmp_path/'global.ll'
    module.write_text('target datalayout = "e-p:64:64"\n%Hooks = type { ptr, ptr, ptr }\n@g = internal global %Hooks { ptr @a, ptr @b, ptr @c }\ndeclare void @a()\ndeclare void @b()\ndeclare void @c()\n')
    p=subprocess.run([str(helper),str(module)],input=json.dumps({'global':'g'}),capture_output=True,text=True,check=True)
    q=json.loads(p.stdout)
    assert q['size']==24 and q['initializer_references']==[{'offset':0,'symbol':'a'},{'offset':8,'symbol':'b'},{'offset':16,'symbol':'c'}]
    cache=Path('/home/jiang/projects/patchdec/runs/cjson_examples_20261208_082429/global.sqlite')
    dataset=Path('/home/jiang/projects/patchdec/dataset_cjson_examples_20261208_082429/train.jsonl')
    if not cache.exists():pytest.skip('real33 capture unavailable')
    h=file_sha(dataset)
    report=audit_global_references(cache,helper)
    records=[e for e in report['evidence'] if e['function']=='print' and e['optimization']=='O1']
    assert len(records)==2 and all(e['reliable_object_identity'] for e in records)
    assert all(e['ir_alias']=='pir_only0' and e['native_global']=='global_hooks' and e['elf_section']=='.data' for e in records)
    assert all(not e['assembly_modified'] and e['code_references'] for e in records)
    assert file_sha(dataset)==h
