"""Complete captured modules survive publication and can be used by LLVM passes."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest
from integration_tests.test_integration import fixture, attach_modules, export_dir
from patchdec_pipeline.common import file_sha
from patchdec_pipeline.store import create


def row_with_modules(root, sid='s1', **kw):
    root.mkdir(parents=True, exist_ok=True)
    row=attach_modules(fixture(sid=sid, **kw),root)
    row.update(assembly_raw_before='target: mov eax, 1\n',assembly_raw_after='target: mov eax, 2\n')
    # Deliberately incomplete function-only fields must never become the exported IR.
    row['llvm_ir_before']='define i32 @target() { ret i32 1 }'
    row['llvm_ir_after']='define i32 @target() { ret i32 2 }'
    return row


def test_original_bytes_exact_fields_and_ll_pass_roundtrip(tmp_path):
    from patchdec_pipeline.llvm_dataset import training_row, FIELDS
    row=row_with_modules(tmp_path)
    path=Path(row['metadata']['module_ir_before'])
    raw=path.read_bytes().replace(b'\n',b'\r\n')+b'\r\n!named = !{!0}\r\n!0 = !{!"kept"}\r\n'
    path.write_bytes(raw)
    row['normalization_context_used']['before']['ir_sha256']=file_sha(path)
    out=training_row(row,tmp_path,'opt-18',30,set())
    assert list(out)==list(FIELDS)
    assert len(out)==15
    assert out['llvm_ir_before'].encode()==raw
    assert '@unrelated' in out['llvm_ir_before'] and '@message' in out['llvm_ir_before']
    assert out['source_normalized_before']==row['source_canonical_before']
    restored=json.loads(json.dumps(out))['llvm_ir_before'].encode()
    path=tmp_path/'roundtrip.ll';path.write_bytes(restored)
    subprocess.run(['opt-18','-passes=verify,instcombine','-S',str(path),'-o',str(tmp_path/'passed.ll')],check=True,capture_output=True)
    assert path.read_bytes()==raw


@pytest.mark.parametrize('fault',['missing','hash','invalid'])
def test_bad_modules_fail_without_function_field_fallback(tmp_path,fault):
    from patchdec_pipeline.llvm_dataset import training_row
    row=row_with_modules(tmp_path);p=Path(row['metadata']['module_ir_before'])
    if fault=='missing':p.unlink()
    else:
        p.write_text('not LLVM IR')
        if fault=='invalid':row['normalization_context_used']['before']['ir_sha256']=file_sha(p)
    with pytest.raises((ValueError,FileNotFoundError)):
        training_row(row,tmp_path,'opt-18',30,set())


def test_global_blocks_publication_audit_and_resume(tmp_path):
    from patchdec_pipeline.llvm_dataset import publish_llvm, audit_llvm
    rows=[row_with_modules(tmp_path/'a','a'),row_with_modules(tmp_path/'b','b',after_num=3),
          row_with_modules(tmp_path/'c','c',before_num=5,after_num=6),
          row_with_modules(tmp_path/'bad','bad',before_num=7,after_num=8)]
    rows[1]['assembly_normalized_after']=rows[0]['assembly_normalized_after']
    Path(rows[3]['metadata']['module_ir_after']).unlink()
    export_dir(tmp_path/'input',rows)
    db=create(tmp_path/'global.sqlite',[tmp_path/'input'],{'profile':'llvm'})
    try:
        result=publish_llvm(db,tmp_path/'out',tmp_path,'opt-18',30,{})
        assert result['variants']=={'train':1,'validation':0,'test':0}
        assert sum(result['rejected'].values())==3
        assert audit_llvm(tmp_path/'out','opt-18',30)['issues']==[]
        assert json.loads((tmp_path/'out/train.jsonl').read_text())['sample_id']=='c'
        # Publication is deterministic and does not depend on augmentation status.
        publish_llvm(db,tmp_path/'out2',tmp_path,'opt-18',30,{})
        assert (tmp_path/'out/train.jsonl').read_bytes()==(tmp_path/'out2/train.jsonl').read_bytes()
        (tmp_path/'out/train.jsonl').write_text('')
        assert audit_llvm(tmp_path/'out','opt-18',30)['issues']
    finally:db.close()


def test_zero_valid_modules_never_publishes(tmp_path):
    from patchdec_pipeline.llvm_dataset import publish_llvm
    row=row_with_modules(tmp_path/'a');Path(row['metadata']['module_ir_after']).unlink()
    export_dir(tmp_path/'input',[row]);db=create(tmp_path/'cache',[tmp_path/'input'],{})
    try:
        with pytest.raises(ValueError,match='no eligible'):
            publish_llvm(db,tmp_path/'out',tmp_path,'opt-18',30,{})
        assert not (tmp_path/'out').exists()
    finally:db.close()


def test_independent_cli_has_no_patchir_options():
    root=Path(__file__).resolve().parents[1]
    p=subprocess.run([sys.executable,str(root/'scripts/generate_llvm_dataset.py'),'--help'],capture_output=True,text=True)
    assert p.returncode==0,p.stderr
    assert '--plugin' not in p.stdout and '--patchir-jobs' not in p.stdout
    assert '--opts' in p.stdout


def test_real_batched_generation_resume_without_plugin(tmp_path):
    import yaml
    if not all(shutil.which(t) for t in ('clang-18','clang-format-18','opt-18','llc-18','llvm-objdump-18')):
        pytest.skip('LLVM18 required')
    root=Path(__file__).resolve().parents[1];pd=root.parent/'patchdec-dataset'
    if not (pd/'patchdec/cli.py').is_file():pytest.skip('historical builder required')
    repos=tmp_path/'repos';repos.mkdir()
    for name,mul,old,new in [('alpha',3,1,2),('beta',7,3,4)]:
        repo=repos/name;repo.mkdir()
        def git(*args):
            return subprocess.check_output(['git','-C',str(repo),*args],stderr=subprocess.STDOUT)
        git('init','-q');git('config','user.name','Fixture');git('config','user.email','fixture@example.test')
        for value in (old,new):
            (repo/'calc.c').write_text(f'int calc(int x) {{ return x * {mul} + {value}; }}\n')
            git('add','.');git('commit','-qm',str(value))
    config=tmp_path/'base.yaml'
    config.write_text(yaml.safe_dump({'toolchain':{'major':18},'build':{'inner_jobs':1},
        'mining':{'parser':'tree-sitter','min_tokens':1,'max_tokens':1000,'max_lines':100},
        'projects':[{'name':name,'url':'local-'+name,'ref':'HEAD','build':{'kind':'manual','flags':[]}} for name in ('alpha','beta')],
        'splits':{'train':['alpha'],'test':['beta'],'validation':[]}}))
    command=[sys.executable,str(root/'scripts/generate_llvm_dataset.py'),
        '--patchdec-root',str(pd),'--git-root',str(repos),'--base-config',str(config),
        '--work-root',str(tmp_path/'work'),'--out',str(tmp_path/'out'),
        '--batch-size','1','--batch-processes','2','--opts','0,1,2,3','--no-progress']
    def run(extra=()):
        result=subprocess.run(command+list(extra),capture_output=True,text=True,timeout=150)
        logs='\n'.join(str(p)+'\n'+p.read_text()[-3000:] for p in (tmp_path/'work').glob('batch-*/*.log'))
        assert result.returncode==0,result.stderr+result.stdout+logs
    run()
    manifest=json.loads((tmp_path/'out/manifest.json').read_text())
    assert manifest['variants']=={'train':4,'validation':0,'test':4}
    assert not list((tmp_path/'work').rglob('patchir.sqlite'))
    assert json.loads((tmp_path/'work/run.json').read_text())['plugin_sha256'] is None
    for split in ('train','test'):
        for row in map(json.loads,(tmp_path/'out'/(split+'.jsonl')).read_text().splitlines()):
            for side in ('before','after'):
                assert 'target triple' in row['llvm_ir_'+side]
                subprocess.run(['opt-18','-passes=verify','-disable-output','-'],input=row['llvm_ir_'+side],text=True,check=True,capture_output=True)
    original=(tmp_path/'out/train.jsonl').read_bytes()
    run(['--resume'])
    assert (tmp_path/'out/train.jsonl').read_bytes()==original
    shutil.rmtree(tmp_path/'out');run(['--resume'])
    assert (tmp_path/'out/train.jsonl').read_bytes()==original
