import json
from pathlib import Path
import tempfile
import unittest
from patchdec_pipeline.common import SPLITS
from integration_tests.test_integration import fixture, export_dir
from patchdec_pipeline.store import create, report


class TaskDataTests(unittest.TestCase):
    def test_task_variants_conflicts_and_split_quarantine(self):
        from patchdec_pipeline.task_data import convert
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); src=root/'minimal';src.mkdir()
            def row(sid,asm='asm',label='c',pir='pir'):
                return dict(sample_id=sid,project='p',patch_id='x',optimization=sid,
                    assembly_normalized_before=asm,assembly_normalized_after=asm+'after',
                    source_normalized_diff=label,patchir_diff=pir)
            rows=[row('z'),row('a'),row('c','conflict','one'),row('d','conflict','two'),row('e','conflict','three'),row('cross','cross')]
            for split in SPLITS:
                data=rows if split=='train' else [row('other','cross')] if split=='test' else []
                (src/(split+'.jsonl')).write_text(''.join(json.dumps(r)+'\n' for r in data))
            original=(src/'train.jsonl').read_bytes()
            keep=convert(src,root/'keep');dedup=convert(src,root/'dedup',deduplicate=True)
            self.assertEqual(keep['tasks']['asm_to_c']['rows'],2)
            self.assertEqual(dedup['tasks']['asm_to_c']['rows'],1)
            self.assertEqual(keep['tasks']['asm_to_patchir']['rows'],5)
            self.assertEqual(dedup['tasks']['asm_to_patchir']['rows'],2)
            self.assertEqual(keep['tasks']['patchir_to_c']['quarantined_rows'],7)
            provenance=json.loads((root/'dedup/asm_to_c/provenance.json').read_text())
            self.assertEqual([m['sample_id'] for m in provenance[0]['members']],['a','z'])
            self.assertEqual(dedup['tasks']['asm_to_c']['quarantined_rows'],5)
            data=json.loads((root/'dedup/asm_to_c/train.jsonl').read_text())
            self.assertEqual(data['sample_id'],'a')
            self.assertEqual(json.loads(data['input']),['asm','asmafter'])
            self.assertEqual((src/'train.jsonl').read_bytes(),original)
            with self.assertRaises(FileExistsError):convert(src,root/'keep')
            with self.assertRaises(ValueError):convert(src,src/'nested')

    def test_real33_exact_task_input_counts_when_available(self):
        path=Path('/home/jiang/projects/patchdec/dataset_cjson_examples_20261208_072647/train.jsonl')
        if not path.exists():self.skipTest('real33 fixture unavailable')
        rows=[json.loads(line) for line in path.read_text().splitlines() if line.strip()]
        self.assertEqual(len(rows),33)
        self.assertEqual(len({(r['assembly_normalized_before'],r['assembly_normalized_after']) for r in rows}),28)
        self.assertEqual(len({r['patchir_diff'] for r in rows}),27)

    def test_single_split_component_preserves_all_variants(self):
        from patchdec_pipeline.store import raw_source_endpoint_hash
        self.assertNotEqual(raw_source_endpoint_hash('int f();'),raw_source_endpoint_hash('int f(); '))
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);a=fixture('a');b=fixture('b',variant='O3');b['patch_id']=a['patch_id']
            export_dir(root/'in',[a,b]);db=create(root/'index.db',[root/'in'],{})
            self.assertEqual(list(db.execute('SELECT selected,status FROM rows')),[(1,'pending'),(1,'pending')])
            self.assertEqual(report(db)['endpoint_components']['components'],1)
            db.close()

    def test_endpoint_transitive_component_quarantines_all_members(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            a=fixture('a');b=fixture('b',before_num=2,after_num=3)
            c=fixture('c',split='test',before_num=3,after_num=4)
            same=fixture('same',before_num=10,after_num=11);same['patch_id']=a['patch_id']
            unrelated=fixture('u',before_num=20,after_num=21)
            export_dir(root/'in',[a,b,c,same,unrelated]);db=create(root/'index.db',[root/'in'],{})
            blocked={r[0] for r in db.execute("SELECT sid FROM rows WHERE status='blocked'")}
            self.assertEqual(blocked,{'a','b','c','same'})
            stats=report(db)['endpoint_components']
            self.assertEqual(stats['components'],2);self.assertEqual(stats['mixed_split_components'],1)
            self.assertEqual(sorted(len(g['members']) for g in stats['groups']),[1,4])
            db.close()
