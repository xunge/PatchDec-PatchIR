import json
import sqlite3
from unittest.mock import patch
import pytest
from patchdec_pipeline import minimal
from patchdec_pipeline.generation import parser
from patchdec_pipeline.__main__ import main


def cache(profile='full',view='model'):
    db=sqlite3.connect(':memory:')
    db.execute('CREATE TABLE meta(key TEXT,value TEXT)')
    db.execute('INSERT INTO meta VALUES (?,?)',('spec',json.dumps({'config':{'patchir_profile':profile,'view':view}})))
    return db


def test_profile_defaults_and_native_guard():
    assert parser().get_default('patchir_profile')=='full'
    with pytest.raises(ValueError,match='requires --view model'):
        main(['build','--inputs','unused','--cache','unused','--view','native','--patchir-profile','lite'])


def test_full_publication_unmodified(tmp_path):
    with patch.object(minimal,'_publish_full',return_value={'full':True}) as pub:
        assert minimal.publish_minimal(cache(),tmp_path/'data')=={'full':True}
        assert pub.call_args.args[1]==tmp_path/'data'


def test_lite_publishes_full_first_and_projects_separately(tmp_path):
    full=tmp_path/'data.full'
    with patch.object(minimal,'_publish_full',return_value={}) as pub, patch('patchdec_pipeline.project_dataset.project_dataset',return_value={'patchir_profile':'lite'}) as project:
        result=minimal.publish_minimal(cache('lite'),tmp_path/'data')
        assert pub.call_args.args[1]==full
        assert project.call_args.args==(full,tmp_path/'data')
        assert result['patchir_profile']=='lite'


def test_native_profile_rejected_before_publication(tmp_path):
    with patch.object(minimal,'_publish_full') as pub, pytest.raises(ValueError,match='requires --view model'):
        minimal.publish_minimal(cache('lite','native'),tmp_path/'data')
    pub.assert_not_called()


def test_completed_lite_generation_resume_uses_source_audit(tmp_path):
    from types import SimpleNamespace
    from patchdec_pipeline.generation import generate
    from patchdec_pipeline.common import digest
    spec={'tools':{'opt':'opt-18'}}
    work=tmp_path/'work';work.mkdir();out=tmp_path/'data';out.mkdir()
    (work/'run.json').write_text(json.dumps(spec))
    (out/'manifest.json').write_text(json.dumps({'provenance':{'run_sha256':digest(spec)}}))
    a=SimpleNamespace(work_root=str(work),out=str(out),dry_run=False,retry_failed=False,resume=True,llvm_only=False,patchir_profile='lite')
    with patch('patchdec_pipeline.generation.preflight',return_value=({},spec,{})), patch('patchdec_pipeline.project_dataset.audit_projected_dataset',return_value={'issues':[]}) as audit:
        assert generate(a)==0
        assert audit.call_args.args==(out,tmp_path/'data.full')
