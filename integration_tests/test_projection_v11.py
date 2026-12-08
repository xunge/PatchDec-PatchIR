"""Assembly protocol integration and safe artifact upgrade contracts."""
import copy
import json
from pathlib import Path
import unittest
from patchdec_pipeline.common import full_diff

class ArtifactUpgradeTests(unittest.TestCase):
    def test_rejects_clang14_before_accessing_artifacts(self):
        from patchdec_pipeline.assembly_upgrade import reextract_row
        with self.assertRaisesRegex(ValueError,'Clang 18'):
            reextract_row({'compiler_version':'clang version 14.0.6'})

    def test_cached_source_and_patchir_are_unchanged_on_real_reextraction(self):
        from patchdec_pipeline.assembly_upgrade import reextract_row
        source=Path('/home/jiang/projects/patchdec/runs/cjson_more/batch-01/normalized/train.jsonl')
        if not source.exists():self.skipTest('local cjson cached capture absent')
        with source.open() as stream:row=json.loads(next(stream))
        before=copy.deepcopy(row)
        new=reextract_row(row,context_store=str(source.parents[1]/'workspace/cache/contexts_v31'))
        self.assertEqual(row,before)
        for key in ('source_before','source_after','source_canonical_before','source_canonical_after',
                    'source_canonical_diff','identifier_mapping','function_symbol_mapping'):
            self.assertEqual(new[key],before[key])
        self.assertEqual(new['normalization_version'],'captured-context-paired-v3.3.0')
        asm=new['assembly_normalized_before']
        self.assertTrue(asm.startswith('func0:\n'));self.assertNotIn('%rbp',asm)
        self.assertNotRegex(asm,r'(?m)^\s*[0-9a-f]+:')
        q=new['normalization_quality']['binary_validation']['projection']['before']
        for name in ('instruction_bytes_equal','instruction_order_equal','local_labels_equal','data_equal','function_slots_only','reversible'):
            self.assertTrue(q[name],name)

class ProtocolTests(unittest.TestCase):
    def test_new_manifest_version_and_exact16_fields(self):
        from patchdec_pipeline.common import VERSION
        from patchdec_pipeline.minimal import IDENTITY,CONTENT
        self.assertEqual(VERSION,'captured-context-paired-v3.3.0')
        self.assertEqual(len(IDENTITY+CONTENT),16)

    def test_same_asm_different_patchir_labels_blocked(self):
        import tempfile
        from integration_tests.test_integration import fixture,export_dir,attach_modules,fake_result
        from patchdec_pipeline.store import create
        from patchdec_pipeline.export import prepare_cohort
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);a=attach_modules(fixture('a'),d);b=attach_modules(fixture('b'),d)
            b['patch_id']=a['patch_id']
            inp=d/'in';export_dir(inp,[a,b]);db=create(d/'cache',[inp],{'test':True})
            x=fake_result(a);y=fake_result(b)
            y['patchir_after']=y['patchir_after'].replace(', 2',', 3')
            y['patchir_diff']=full_diff(y['patchir_before'],y['patchir_after'])
            db.execute("UPDATE rows SET status='ok',result=? WHERE sid='a'",(json.dumps(x),))
            db.execute("UPDATE rows SET status='ok',result=? WHERE sid='b'",(json.dumps(y),));db.commit()
            prepare_cohort(db)
            rows=list(db.execute("SELECT sid,reason FROM ir_blocks WHERE reason='conflicting_task_labels:asm_to_patchir'"))
            db.close();self.assertEqual({r[0] for r in rows},{'a','b'})

class StrictProtocolTests(unittest.TestCase):
    def test_new_source_protocol_requires_new_binary_validation(self):
        from integration_tests.test_integration import fixture
        from patchdec_pipeline.common import validate_row
        row=fixture();row.pop('assembly_protocol',None)
        with self.assertRaisesRegex(ValueError,'assembly protocol'):validate_row(row,'train')
