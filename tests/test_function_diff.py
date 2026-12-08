from pathlib import Path
import tempfile
import unittest
import test_cli

class FunctionDiffTests(unittest.TestCase):
    run_cli=test_cli.CLITests.run_cli

    def test_retained_main_only_full_context_no_comments_or_other_files(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td)
            ir='''@llvm.compiler.used = appending global [1 x ptr] [ptr @target], section "llvm.metadata"
define i32 @helper() { ret i32 99 }
define i32 @target(i32 %x) {
 %v = add i32 %x, 1
 ret i32 %v
}
'''
            (d/'a.ll').write_text(ir);(d/'b.ll').write_text(ir.replace('%x, 1','%x, 2'))
            p=self.run_cli('function-diff',d/'a.ll',d/'b.ll','-o',d/'out/patch.diff')
            self.assertEqual(p.returncode,0,p.stderr)
            patch=(d/'out/patch.diff').read_text()
            self.assertTrue(patch.startswith(' define i32 @target'),patch)
            self.assertFalse(any(line.startswith(('--- ', '+++ ', '@@ ')) for line in patch.splitlines()))
            self.assertIn('   ret i32',patch)
            self.assertNotIn('@helper',patch)
            self.assertNotIn('compiler.used',patch)
            self.assertNotIn(';',patch)
            self.assertEqual([x.name for x in (d/'out').iterdir()],['patch.diff'])

    def test_ambiguous_requires_selection_and_preserves_output(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td); ir='define i32 @a() { ret i32 1 }\ndefine i32 @b() { ret i32 2 }'
            (d/'a.ll').write_text(ir);(d/'b.ll').write_text(ir.replace('ret i32 2','ret i32 3'))
            out=d/'patch.diff';out.write_text('SENTINEL')
            self.assertNotEqual(self.run_cli('function-diff',d/'a.ll',d/'b.ll','-o',out).returncode,0)
            self.assertEqual(out.read_text(),'SENTINEL')
            p=self.run_cli('function-diff',d/'a.ll',d/'b.ll','--function','b','-o',out)
            self.assertEqual(p.returncode,0,p.stderr)
            self.assertIn('define i32 @b',out.read_text())
            self.assertNotIn('@a',out.read_text())

    def test_no_input_overwrite(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'in.ll';ir='define void @f() { ret void }';p.write_text(ir)
            self.assertNotEqual(self.run_cli('function-diff',p,p,'-o',p).returncode,0)
            self.assertEqual(p.read_text(),ir)

    def test_quoted_semicolon_preserved_and_helper_only_edit_excluded(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td)
            ir='''@llvm.compiler.used = appending global [1 x ptr] [ptr @target], section "llvm.metadata"
define i32 @helper() { ret i32 1 }
define i32 @target() "note"="a;b" { ret i32 2 }
'''
            (d/'a.ll').write_text(ir);(d/'b.ll').write_text(ir.replace('ret i32 2','ret i32 3'))
            p=self.run_cli('function-diff',d/'a.ll',d/'b.ll','-o',d/'out.diff')
            self.assertEqual(p.returncode,0,p.stderr)
            # Attribute definitions stay in full module context; no comment
            # scanner may truncate a semicolon inside an LLVM string.
            from patchir.presentation import function_text
            self.assertEqual(function_text({'definition':'define void @"a;b"() { ; comment\n ret void\n}\n'}),
                             'define void @"a;b"() {\n ret void\n}\n')
            (d/'b.ll').write_text(ir.replace('ret i32 1','ret i32 9'))
            p=self.run_cli('function-diff',d/'a.ll',d/'b.ll','-o',d/'out.diff')
            self.assertEqual(p.returncode,0,p.stderr)
            self.assertEqual((d/'out.diff').read_text(),'')

    def test_model_audit_preserves_original_and_lossless_contracts(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td)
            ir='define i32 @f(ptr noundef %p) { %v = load i32, ptr %p, align 4, !annotation !0\nret i32 %v }\n!0 = !{!"before"}'
            (d/'a.ll').write_text(ir);(d/'b.ll').write_text(ir.replace('!"before"','!"after"'))
            p=self.run_cli('function-diff',d/'a.ll',d/'b.ll','-o',d/'model.diff','--audit-dir',d/'audit')
            self.assertEqual(p.returncode,0,p.stderr)
            self.assertEqual((d/'model.diff').read_text(),'')
            self.assertEqual((d/'audit/before.original.ll').read_text(),ir)
            self.assertIn('annotation',(d/'audit/before.pir').read_text())
            self.assertTrue((d/'audit/patch.diff').read_text())
            # An ordinary instruction edit still retains metadata and attributes
            # in the explicit legacy presentation.
            (d/'b.ll').write_text(ir.replace('ret i32 %v','ret i32 2'))
            p=self.run_cli('function-diff',d/'a.ll',d/'b.ll','-o',d/'full.diff','--lossless')
            self.assertEqual(p.returncode,0,p.stderr)
            for token in ('noundef','align 4','!annotation'):
                self.assertIn(token,(d/'full.diff').read_text())
