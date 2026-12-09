"""Explicit code adoption is restricted to unfinished historical builds."""
import json
from pathlib import Path
import pytest
from patchdec_pipeline.generation import check_identity, parser


def specs():
    old={'code_sha256':'old','options':{'llvm_only':True},'refs':{'p':'commit'},'tools':{'clang':'same'}}
    new={**old,'code_sha256':'new'}
    return old,new


def test_explicit_build_resume_preserves_original_and_adopts_only_code(tmp_path):
    old,new=specs();(tmp_path/'run.json').write_text(json.dumps(old))
    check_identity(tmp_path,new,True,allow_build_code_change=True)
    assert json.loads((tmp_path/'run.json').read_text())==new
    history=json.loads((tmp_path/'code-resume-history.json').read_text())
    assert history[-1]['previous_spec']==old
    assert history[-1]['new_code_sha256']=='new'
    check_identity(tmp_path,new,True,allow_build_code_change=True)
    assert len(json.loads((tmp_path/'code-resume-history.json').read_text()))==1


@pytest.mark.parametrize('fault',['refs','tools','not_llvm','normalize','normalize_cache','export','global'])
def test_build_resume_rejects_other_changes_and_downstream_work(tmp_path,fault):
    old,new=specs()
    if fault in ('refs','tools'):new[fault]={'changed':'value'}
    if fault=='not_llvm':old['options']=new['options']={'llvm_only':False}
    (tmp_path/'run.json').write_text(json.dumps(old))
    files={'normalize':'batch-01/normalize.done.json','normalize_cache':'batch-01/normalization.sqlite.tmp',
           'export':'batch-01/normalized/train.jsonl','global':'global.sqlite'}
    if fault in files:
        p=tmp_path/files[fault];p.parent.mkdir(parents=True,exist_ok=True);p.write_text('present')
    with pytest.raises(ValueError):check_identity(tmp_path,new,True,allow_build_code_change=True)
    assert json.loads((tmp_path/'run.json').read_text())==old


def test_default_remains_strict_and_flag_is_not_a_data_option(tmp_path):
    old,new=specs();(tmp_path/'run.json').write_text(json.dumps(old))
    with pytest.raises(ValueError):check_identity(tmp_path,new,True)
    assert '--resume-build-code-change' in parser(llvm_only=True).format_help()
    assert '--resume-build-code-change' not in parser().format_help()


def test_build_worktree_named_raw_is_not_a_downstream_export(tmp_path):
    old,new=specs();(tmp_path/'run.json').write_text(json.dumps(old))
    (tmp_path/'batch-01/workspace/work/project/src/raw').mkdir(parents=True)
    check_identity(tmp_path,new,True,allow_build_code_change=True)
    assert json.loads((tmp_path/'run.json').read_text())==new


def test_downstream_attempt_also_blocks_adoption(tmp_path):
    old,new=specs();(tmp_path/'run.json').write_text(json.dumps(old))
    p=tmp_path/'batch-01/attempt-001/normalization.sqlite';p.parent.mkdir(parents=True);p.touch()
    with pytest.raises(ValueError):check_identity(tmp_path,new,True,allow_build_code_change=True)
