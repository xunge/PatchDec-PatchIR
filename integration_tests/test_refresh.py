"""Refresh is an immutable-artifact, forced PatchIR strategy."""
import copy
import unittest
from unittest.mock import patch
from patchdec_pipeline.common import full_diff


class RefreshTests(unittest.TestCase):
    def row(self):
        row={'assembly_protocol':'elf-intel-v1.1','source_canonical_before':'int f(){return 1;}\n',
             'source_canonical_after':'int f(){return 2;}\n'}
        for key in ('assembly_raw_before','assembly_raw_after','assembly_normalized_before','assembly_normalized_after'):
            row[key]=key+'\n'
        row.update(source_before=row['source_canonical_before'],source_after=row['source_canonical_after'])
        row['source_canonical_diff']=full_diff(row['source_canonical_before'],row['source_canonical_after'])
        return row

    def test_parser_installation_and_diff_protocol_change_cache_identity(self):
        import importlib.metadata
        from patchdec_pipeline.refresh import source_diff_identity
        from patchdec_pipeline.common import digest
        with patch('importlib.metadata.version',side_effect=importlib.metadata.PackageNotFoundError):
            missing=source_diff_identity()
        self.assertEqual(missing['source_diff_parser_versions']['tree-sitter-c'],'unavailable')
        with patch('importlib.metadata.version',return_value='1.0'):
            installed=source_diff_identity()
            with patch('patchdec_pipeline.source_diff.SOURCE_DIFF_VERSION','new-protocol'):
                changed=source_diff_identity()
        self.assertNotEqual(digest(missing),digest(installed))
        self.assertNotEqual(digest(installed),digest(changed))

    def test_preserves_source_and_all_assembly_fields(self):
        from patchdec_pipeline.refresh import prepare_row, FROZEN_FIELDS
        row=self.row()
        with patch('patchdec_pipeline.assembly_upgrade.reextract_row',return_value=copy.deepcopy(row)) as verify:
            new=prepare_row(row,source_diff_mode='line')
        verify.assert_called_once()
        for key in FROZEN_FIELDS:self.assertEqual(new[key],row[key])
        self.assertEqual(new['source_diff_quality']['requested_mode'],'line')

    def test_rejects_every_changed_assembly_field_and_protocol(self):
        from patchdec_pipeline.refresh import prepare_row, ASSEMBLY_FIELDS
        for field in (*ASSEMBLY_FIELDS,'assembly_protocol'):
            with self.subTest(field=field):
                row=self.row();checked=copy.deepcopy(row);checked[field]='changed'
                with patch('patchdec_pipeline.assembly_upgrade.reextract_row',return_value=checked):
                    with self.assertRaisesRegex(ValueError,'assembly'):prepare_row(row,source_diff_mode='line')

    def test_refresh_forces_augment_even_with_valid_cache(self):
        from patchdec_pipeline.refresh import compute_patchir
        row=self.row();config={'plugin_sha256':'new'}
        with patch('patchdec_pipeline.upgrade.reusable_patchir',side_effect=AssertionError('reuse forbidden')), \
             patch('patchdec_pipeline.upgrade.augment',return_value={'fresh':True}) as fresh:
            self.assertEqual(compute_patchir(row,config),{'fresh':True})
        fresh.assert_called_once_with(row,config)


class RealCachedRefreshTests(unittest.TestCase):
    def test_cjson_refresh_never_compiles_and_never_reuses_patchir(self):
        import os
        import json
        import sqlite3
        import tempfile
        import subprocess
        from pathlib import Path
        from argparse import Namespace
        from patchdec_pipeline.refresh import refresh, FROZEN_FIELDS
        from patchdec_pipeline.upgrade import discover, candidates
        from patchdec_pipeline.minimal import IDENTITY, CONTENT, audit_minimal
        root=Path(__file__).resolve().parents[1]
        old=Path(os.environ.get('PATCHDEC_REFRESH_REAL_ROOT',str(root/'output/v1.1-cjson-upgraded-work')))
        if not (old/'batch-01/normalized/manifest.json').is_file():self.skipTest('no current-protocol cjson artifact cache')
        original_run=subprocess.run
        def guard(argv,*args,**kwargs):
            executable=Path(str(argv[0])).name if isinstance(argv,(list,tuple)) else str(argv)
            if executable.startswith(('clang','gcc','g++','cmake','make','ninja')):
                raise AssertionError('refresh invoked a compiler/build: '+str(argv))
            return original_run(argv,*args,**kwargs)
        with tempfile.TemporaryDirectory() as tmp:
            args=Namespace(old_work_root=str(old),work_root=tmp+'/work',out=tmp+'/data',
                plugin=str(root/'build/PatchIR.so'),opt='opt-18',objdump='llvm-objdump-18',
                timeout=300,max_module_mb=64,limit=1,include_quarantine=False,
                resume=False,retry_failed=False,assembly_format='compact',
                assembly_data_mode='referenced-constants',source_diff_mode='ast')
            with patch('subprocess.run',side_effect=guard), \
                 patch('patchdec_pipeline.upgrade.reusable_patchir',side_effect=AssertionError('reuse forbidden')):
                counts=refresh(args)
                self.assertEqual(counts['failed'],0)
                self.assertEqual(counts['patchir_recomputed'],1)
                self.assertEqual(counts.get('patchir_reused',0),0)
                prior=next(candidates(discover(old)[0]))
                with sqlite3.connect(tmp+'/work/batch-01/refresh.sqlite') as db:
                    payload,result=db.execute("SELECT payload,result FROM state WHERE status='ok'").fetchone()
                    after=json.loads(payload)
                    for field in FROZEN_FIELDS:self.assertEqual(after[field],prior[field])
                    self.assertTrue(json.loads(result)['patchir_quality']['native_full_modules_verified'])
                final=[json.loads(line) for split in ('train','validation','test')
                    for line in Path(tmp+'/data',split+'.jsonl').read_text().splitlines()]
                self.assertEqual(len(final),1)
                self.assertEqual(set(final[0]),set(IDENTITY+CONTENT))
                self.assertEqual(audit_minimal(tmp+'/data')['issues'],[])
                args.resume=True
                with patch('patchdec_pipeline.upgrade.augment',side_effect=AssertionError('resume recomputed')):
                    self.assertEqual(refresh(args)['failed'],0)
                import importlib.metadata
                original_version=importlib.metadata.version
                def changed_parser(name):
                    return 'changed-parser-build' if name=='tree-sitter-c' else original_version(name)
                with patch('importlib.metadata.version',side_effect=changed_parser):
                    with self.assertRaisesRegex(ValueError,'configuration changed'):refresh(args)
                args.source_diff_mode='line'
                with self.assertRaisesRegex(ValueError,'configuration changed'):refresh(args)
