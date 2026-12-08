"""Migration cache identity tests: no historical compiler is invoked."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from patchdec_pipeline.upgrade import reusable_patchir, candidates, discover, source_gate, upgrade, migration_code_digest
from patchdec_pipeline.common import full_diff


class UpgradeCacheTests(unittest.TestCase):
    def fixture(self):
        row={'function_name':'f','function_symbol_mapping':{'f':'func0'},
             'identifier_mapping':{s:{'context_aliases':[]} for s in ('before','after')},
             'normalization_context_used':{s:{'ir_sha256':s*16} for s in ('before','after')},
             'source_canonical_before':'int func0(){return 1;}\n','source_canonical_after':'int func0(){return 2;}\n'}
        row['source_canonical_diff']=full_diff(row['source_canonical_before'],row['source_canonical_after'])
        result={'patchir_before':'define @func0 1\n','patchir_after':'define @func0 2\n',
                'patchir_symbol_mapping':{s:{'f':'func0'} for s in ('before','after')},
                'patchir_quality':{'function':'f','original_modules_verified':True,'native_full_modules_verified':True,
                                  'engine_llvm_major':18,'flags':[],'eligible':True,
                                  'input_modules':{s:{'sha256':s*16} for s in ('before','after')}}}
        result['patchir_diff']=full_diff(result['patchir_before'],result['patchir_after'])
        cfg={'plugin_sha256':'plugin','view':'model','raw':False}
        return row,result,cfg

    def test_reuses_identity_but_not_old_assembly(self):
        row,result,cfg=self.fixture();new=copy.deepcopy(row);new['assembly_normalized_before']='new format'
        self.assertIs(reusable_patchir(row,new,result,cfg,cfg),result)

    def test_rejects_stale_plugin_source_ir_mapping_and_quality(self):
        for mutation in ('plugin','source','ir','mapping','quality'):
            with self.subTest(mutation=mutation):
                row,result,cfg=self.fixture();new=copy.deepcopy(row);new_cfg=dict(cfg)
                if mutation=='plugin':new_cfg['plugin_sha256']='changed'
                if mutation=='source':new['source_canonical_before']='different'
                if mutation=='ir':new['normalization_context_used']['before']['ir_sha256']='changed'
                if mutation=='mapping':result['patchir_symbol_mapping']['before']['f']='func8'
                if mutation=='quality':result['patchir_quality']['flags']=['unsupported']
                with self.assertRaises(ValueError):reusable_patchir(row,new,result,cfg,new_cfg)

    def test_discovers_splits_and_optional_full_quarantine(self):
        with tempfile.TemporaryDirectory() as tmp:
            batch=Path(tmp)/'batch-01';norm=batch/'normalized';norm.mkdir(parents=True)
            for split in ('train','validation','test'):(norm/(split+'.jsonl')).write_text('')
            (norm/'manifest.json').write_text('{}')
            row={'sample_id':'a','split':'train','normalization_context_used':{}}
            (norm/'quarantine.jsonl').write_text(json.dumps(row)+'\n'+json.dumps({'sample_id':'summary'})+'\n')
            self.assertEqual(discover(tmp),[batch])
            self.assertEqual(list(candidates(batch)),[])
            self.assertEqual(list(candidates(batch,True)),[row])

    def test_rejects_old_workspace_as_destination_before_writing(self):
        from argparse import Namespace
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'old';root.mkdir()
            args=Namespace(old_work_root=str(root),work_root=str(root),out=str(Path(tmp)/'out'))
            with self.assertRaises(ValueError):upgrade(args)
            self.assertEqual(list(root.iterdir()),[])

    def test_code_fingerprint_tracks_all_migration_components(self):
        import shutil
        project=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            directories=('patchdec_pipeline','patchdec_assembly','scripts/patchdec_v323','patchir')
            for directory in directories:
                files=sorted((project/directory).rglob('*.py'))
                self.assertTrue(files,'missing component '+directory)
                source=files[0]
                target=root/source.relative_to(project);target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(source,target)
            original=migration_code_digest(root)
            for directory in directories:
                with self.subTest(component=directory):
                    target=next((root/directory).rglob('*.py'))
                    contents=target.read_bytes()
                    target.write_bytes(contents+b'\n# fingerprint mutation\n')
                    self.assertNotEqual(migration_code_digest(root),original)
                    target.write_bytes(contents)
                    self.assertEqual(migration_code_digest(root),original)

    def test_unverified_source_is_never_reused(self):
        row,_,_=self.fixture();row['normalization_quality']={'ast_binding_validation':'failed'}
        with self.assertRaises(ValueError):source_gate(row)



class RealCapturedUpgradeTests(unittest.TestCase):
    @unittest.skipUnless(__import__('os').environ.get('PATCHDEC_UPGRADE_REAL_ROOT'),
                         'set PATCHDEC_UPGRADE_REAL_ROOT to opt into read-only captured-artifact integration')
    def test_real_cached_upgrade_preserves_source_and_patchir(self):
        import os
        import sqlite3
        from unittest.mock import patch
        from argparse import Namespace
        from patchdec_pipeline.minimal import IDENTITY, CONTENT, audit_minimal
        from patchdec_pipeline.common import VERSION
        import subprocess
        old=Path(os.environ['PATCHDEC_UPGRADE_REAL_ROOT']).resolve()
        root=Path(__file__).resolve().parents[1]
        original_run=subprocess.run
        def guarded_run(argv,*args,**kwargs):
            if isinstance(argv,(list,tuple)) and Path(str(argv[0])).name.startswith(('clang','gcc','g++')):
                raise AssertionError('migration invoked a compiler: '+str(argv))
            return original_run(argv,*args,**kwargs)
        with tempfile.TemporaryDirectory() as tmp:
            args=Namespace(old_work_root=str(old),work_root=tmp+'/work',out=tmp+'/data',
                           plugin=str(root/'build/PatchIR.so'),opt='opt-18',objdump='llvm-objdump-18',
                           timeout=300,max_module_mb=64,limit=2,include_quarantine=False,
                           resume=False,retry_failed=False,require_cached_patchir=True,
                           assembly_format='compact',assembly_data_mode='referenced-constants')
            with patch('subprocess.run',side_effect=guarded_run):counts=upgrade(args)
            self.assertEqual(counts['patchir_reused'],2)
            self.assertEqual(counts.get('patchir_recomputed',0),0)
            self.assertEqual(counts['failed'],0)
            self.assertGreater(counts['data_references_resolved'],0)
            final=[json.loads(line) for split in ('train','validation','test')
                   for line in Path(tmp+'/data',split+'.jsonl').read_text().splitlines()]
            self.assertEqual(len(final),2)
            for row in final:self.assertEqual(set(row),set(IDENTITY+CONTENT))
            old_batch=discover(old)[0]
            with sqlite3.connect((old_batch/'patchir.sqlite').as_uri()+'?mode=ro',uri=True) as db:
                for row in final:
                    payload,result=db.execute('SELECT payload,result FROM rows WHERE sid=?',(row['sample_id'],)).fetchone()
                    prior=json.loads(payload);prior.update(json.loads(result))
                    for side in ('before','after'):
                        self.assertEqual(row['source_normalized_'+side],prior['source_canonical_'+side])
                        self.assertEqual(row['patchir_'+side],prior['patchir_'+side])
                    self.assertEqual(row['patchir_diff'],prior['patchir_diff'])
            full=json.loads(Path(tmp+'/work/batch-01/normalized/train.jsonl').read_text().splitlines()[0])
            self.assertEqual(full['normalization_version'],VERSION)
            audited=audit_minimal(tmp+'/data',verify_native=True,cache=tmp+'/work/merged.sqlite')
            self.assertEqual(audited['issues'],[])
            self.assertEqual(audited['counts']['binary_samples_reverified'],2)
            args.resume=True
            with patch('subprocess.run',side_effect=guarded_run):resumed=upgrade(args)
            self.assertEqual(resumed['final_training_samples'],2)


if __name__=='__main__':unittest.main()
