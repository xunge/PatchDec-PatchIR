import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = Path(os.environ.get('PATCHIR_PLUGIN', ROOT / 'build/PatchIR.so'))

class PipelineTests(unittest.TestCase):
    def test_plugin_exists(self):
        self.assertTrue(PLUGIN.exists(), 'LLVM PatchIR plugin has not been built')

    def norm(self, ir, mode='patchir'):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            src, out, meta = d/'in.ll', d/'out.pir', d/'out.json'
            src.write_text(ir)
            p = subprocess.run(['opt', '-load-pass-plugin', str(PLUGIN),
                                '-passes='+mode, '-disable-output', str(src)],
                               env={**os.environ, 'PATCHIR_OUTPUT':str(out),
                                    'PATCHIR_ANALYSIS':str(meta)}, capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            text = out.read_text()
            check = subprocess.run(['opt','-passes=verify','-disable-output','-'],
                                   input=text, capture_output=True,text=True)
            self.assertEqual(check.returncode,0,check.stderr)
            return text, json.loads(meta.read_text())

    def test_ssa_names_and_stack_promotion(self):
        a = 'define i32 @f(i32 %x) {\nentry:\n %p = alloca i32\n store i32 %x, ptr %p\n %z = load i32, ptr %p\n ret i32 %z\n}\n'
        b = 'define i32 @f(i32 %arg) {\nstart:\n ret i32 %arg\n}\n'
        self.assertEqual(self.norm(a)[0],self.norm(b)[0])

    def test_branch_inversion(self):
        a = 'define i32 @f(i32 %x) {\ne:\n %c = icmp slt i32 %x, 3\n br i1 %c, label %yes, label %no\nyes:\n ret i32 1\nno:\n ret i32 0\n}\n'
        b = a.replace('slt','sge').replace('label %yes, label %no','label %no, label %yes')
        self.assertEqual(self.norm(a)[0], self.norm(b)[0])

    def test_real_semantic_distinctions(self):
        a = 'define i32 @f(i32 %x) { %z = add i32 %x, 1\n ret i32 %z\n}\n'
        for b in (a.replace(', 1',', 2'), a.replace('add i32','add nsw i32')):
            self.assertNotEqual(self.norm(a)[0], self.norm(b)[0])

    def test_call_and_memory_preserved(self):
        a = 'declare ptr @alloc(i64)\ndefine ptr @f(ptr %p) {\n %r = call ptr @alloc(i64 8)\n store volatile i32 1, ptr %p\n ret ptr %r\n}\n'
        out, meta = self.norm(a)
        self.assertEqual(out.count('call ptr @alloc'),1)
        self.assertIn('store volatile i32 1',out)
        self.assertTrue(meta['functions'])

if __name__ == '__main__':
    unittest.main()
