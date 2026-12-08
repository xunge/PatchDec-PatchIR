import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from test_pipeline import ROOT, PLUGIN

class CLITests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable,'-m','patchir', '--plugin', str(PLUGIN), *map(str,args)],cwd=ROOT,capture_output=True,text=True)

    def test_compare_and_alignment(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td); a=d/'a.ll'; b=d/'b.ll'
            a.write_text('declare void @g(i32)\ndefine i32 @f(i32 %x) {\n %a = add i32 %x, 1\n %b = mul i32 %a, 2\n call void @g(i32 %b)\n ret i32 %b\n}\n')
            b.write_text(a.read_text().replace(' %a =',' %extra = sub i32 %x, 9\n call void @g(i32 %extra)\n %a =',1))
            p=self.run_cli('compare',a,b,'-o',d/'out','--label','different')
            self.assertEqual(p.returncode,0,p.stderr)
            metrics=json.loads((d/'out/metrics.json').read_text())
            self.assertFalse(metrics['equal'])
            self.assertTrue(metrics['patch_detected'])
            out=(d/'out/after.pir').read_text()
            self.assertIn('%v0_0 = add',out)
            self.assertIn('%v0_1 = mul',out)
            self.assertTrue((d/'out/patch.diff').read_text())
            self.assertTrue((d/'out/alignment.json').exists())

    def test_malformed_and_output_input_collision(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td); f=d/'x.ll'; f.write_text('not llvm')
            p=self.run_cli('normalize',f,'-o',d/'x.pir')
            self.assertNotEqual(p.returncode,0)
            self.assertIn('error',p.stderr.lower())
            f.write_text('define void @f() { ret void }')
            p=self.run_cli('normalize',f,'-o',f)
            self.assertNotEqual(p.returncode,0)
            self.assertIn('ret void',f.read_text())

    def test_batch_unknown_metrics_and_failures(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td); (d/'a.ll').write_text('define i32 @f() { ret i32 1 }')
            (d/'b.ll').write_text('define i32 @f() { ret i32 2 }')
            (d/'manifest.json').write_text(json.dumps([
                {'id':'same','before':'a.ll','after':'a.ll','label':'equivalent','optimization_pair':True},
                {'id':'patch','before':'a.ll','after':'b.ll','label':'different'},
                {'id':'unknown','before':'a.ll','after':'b.ll'},
                {'id':'missing','before':'missing.ll','after':'b.ll'}]))
            p=self.run_cli('batch',d/'manifest.json','-o',d/'results')
            self.assertNotEqual(p.returncode,0)
            report=json.loads((d/'results/summary.json').read_text())
            self.assertEqual(report['failed'],1)
            self.assertEqual(report['false_merge_rate'],0)
            self.assertEqual(report['false_split_rate'],0)
            self.assertEqual(report['optimization_consistency'],1)
            self.assertEqual(report['patch_detection_rate'],1)
            self.assertIsNone(report['semantic_preservation_rate'])

if __name__ == '__main__': unittest.main()

class SafetyTests(unittest.TestCase):
    run_cli=CLITests.run_cli
    def test_batch_cannot_overwrite_manifest(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td); (d/'a.ll').write_text('define void @f() { ret void }')
            out=d/'out';out.mkdir()
            manifest=out/'summary.json'
            original=json.dumps([{'id':'x','before':'../a.ll','after':'../a.ll'}])
            manifest.write_text(original)
            p=self.run_cli('batch',manifest,'-o',out)
            self.assertNotEqual(p.returncode,0)
            self.assertEqual(manifest.read_text(),original)

    def test_batch_reserved_id_and_future_inputs(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td); (d/'a.ll').write_text('define void @f() { ret void }')
            manifest=d/'m.json';out=d/'out';out.mkdir()
            future=out/'first';future.mkdir();(future/'before.pir').write_text('SENTINEL')
            manifest.write_text(json.dumps([
                {'id':'first','before':'a.ll','after':'a.ll'},
                {'id':'later','before':'out/first/before.pir','after':'a.ll'}]))
            self.assertNotEqual(self.run_cli('batch',manifest,'-o',out).returncode,0)
            self.assertEqual((future/'before.pir').read_text(),'SENTINEL')
            manifest.write_text(json.dumps([{'id':'summary.json','before':'a.ll','after':'a.ll'}]))
            self.assertNotEqual(self.run_cli('batch',manifest,'-o',out).returncode,0)
            self.assertFalse((out/'summary.json').is_dir())

    def test_failed_publication_preserves_existing_files(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td); (d/'a.ll').write_text('define void @f() { ret void }')
            out=d/'out';out.mkdir();(out/'after.pir').mkdir()
            (out/'before.pir').write_text('SENTINEL')
            self.assertNotEqual(self.run_cli('compare',d/'a.ll',d/'a.ll','-o',out).returncode,0)
            self.assertEqual((out/'before.pir').read_text(),'SENTINEL')
            self.assertFalse((out/'after.unaligned.pir').exists())
            pir=d/'a.pir';pir.write_text('SENTINEL'); (d/'a.pir.json').mkdir()
            self.assertNotEqual(self.run_cli('normalize',d/'a.ll','-o',pir).returncode,0)
            self.assertEqual(pir.read_text(),'SENTINEL')

    def test_alignment_repeated_expression_uses(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td)
            text='declare void @g(i32)\ndeclare void @h(i32)\ndeclare void @j(i32)\ndefine void @f(i32 %x) {\n %a = add i32 %x, 1\n %b = add i32 %x, 1\n call void @g(i32 %a)\n call void @h(i32 %b)\n ret void }'
            (d/'a.ll').write_text(text)
            (d/'b.ll').write_text(text.replace(' %a =',' %z = add i32 %x, 1\n %a =',1).replace(' call void @g',' call void @j(i32 %z)\n call void @g',1))
            p=self.run_cli('compare',d/'a.ll',d/'b.ll','-o',d/'out')
            self.assertEqual(p.returncode,0,p.stderr)
            out=(d/'out/after.pir').read_text()
            self.assertIn('call void @g(i32 %v0_0)',out)
            self.assertIn('call void @h(i32 %v0_1)',out)

    def test_batch_symlink_cannot_overwrite_future_input(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td); (d/'a.ll').write_text('define i32 @f() { ret i32 1 }')
            out=d/'out';out.mkdir();inputs=d/'inputs';inputs.mkdir()
            victim=inputs/'before.pir';original='define i32 @f() { ret i32 99 }';victim.write_text(original)
            (out/'first').symlink_to(inputs,target_is_directory=True)
            manifest=d/'m.json';manifest.write_text(json.dumps([
                {'id':'first','before':'a.ll','after':'a.ll'},
                {'id':'second','before':'inputs/before.pir','after':'a.ll'}]))
            self.assertNotEqual(self.run_cli('batch',manifest,'-o',out).returncode,0)
            self.assertEqual(victim.read_text(),original)
