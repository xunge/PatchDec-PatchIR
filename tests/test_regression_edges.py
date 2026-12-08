"""Semantic and publication regressions retained from experimental tests."""
from pathlib import Path
import tempfile
import unittest
from test_pipeline import PLUGIN
from patchir.driver import Toolchain, normalize, compare, function_diff, PatchIRError
from patchir.presentation import model_function_text, function_text


class RegressionEdgeTests(unittest.TestCase):
    def test_quoted_and_unnamed_values_compare_equal(self):
        pairs = [
            ('define i32 @f(i32 %"input value") { %"some result" = add i32 %"input value", 5\nret i32 %"some result" }',
             'define i32 @f(i32 %different) { %answer = add i32 %different, 5\nret i32 %answer }'),
            ('define i32 @f(i32) { %2 = add i32 %0, 5\nret i32 %2 }',
             'define i32 @f(i32 %x) { %y = add i32 %x, 5\nret i32 %y }'),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            for old,new in pairs:
                a,b=d/'a.ll',d/'b.ll';a.write_text(old);b.write_text(new)
                self.assertEqual(compare(Toolchain(PLUGIN),a,b,d/'pair')['patchir_diff_lines'],0)

    def test_numeric_quoted_name_remains_distinct_from_slot(self):
        ir='define i32 @f(i32 %"0", i32 %0) { %2 = sub i32 %"0", %0\nret i32 %2 }'
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);p=d/'in.ll';p.write_text(ir)
            normalize(Toolchain(PLUGIN),p,d/'out.pir')
            self.assertIn('sub i32 %a0, %a1',(d/'out.pir').read_text())
            self.assertEqual(compare(Toolchain(PLUGIN),p,p,d/'pair')['patchir_diff_lines'],0)

    def test_model_contracts_and_type_value_collision(self):
        ir='%"my type" = type {i32}\ndefine ptr @f(ptr %"my type") { store %"my type" zeroinitializer, ptr %"my type"\nret ptr %"my type" }'
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);p=d/'in.ll';p.write_text(ir)
            f=Toolchain(PLUGIN).transform(p,d/'out.pir',d/'meta.json','patchir-emit')['analysis']['functions'][0]
            with self.assertRaisesRegex(ValueError,'collision'):
                model_function_text(f)
            self.assertIn('%"my type"',function_text(f))
            p.write_text('%struct.Private = type { i8, i32 }\ndefine i32 @f(ptr noundef %p) { %g = getelementptr inbounds %struct.Private, ptr %p, i32 0, i32 1\n%v = load i32, ptr %g, align 4, !annotation !0\nret i32 %v }\n!0 = !{!"keep"}')
            f=normalize(Toolchain(PLUGIN),p,d/'out.pir')['analysis']['functions'][0]
            self.assertIn('load i32, addr.inbounds',model_function_text(f))
            self.assertNotIn('!annotation',model_function_text(f))
            for text in ('!annotation','noundef','align 4','getelementptr inbounds %struct.Private'):
                self.assertIn(text,function_text(f))

    def test_audit_cannot_contain_inputs_or_diff(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);p=d/'in.ll';original='define void @f() { ret void }';p.write_text(original)
            with self.assertRaises(PatchIRError):
                function_diff(Toolchain(PLUGIN),p,p,d/'out.diff',audit=d)
            self.assertEqual(p.read_text(),original)
            audit=d/'audit';audit.mkdir();out=audit/'out.diff';out.write_text('SENTINEL')
            with self.assertRaises(PatchIRError):
                function_diff(Toolchain(PLUGIN),p,p,out,audit=audit)
            self.assertEqual(out.read_text(),'SENTINEL')

    def test_symmetric_self_comparison_and_inserted_quoted_value(self):
        ir='define i32 @f(i1 %c, i32 %a, i32 %b) { entry: br i1 %c, label %left, label %right\nleft: br label %end\nright: br label %end\nend: %p = phi i32 [ %b, %right ], [ %a, %left ]\nret i32 %p }'
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);a,b=d/'a.ll',d/'b.ll';a.write_text(ir)
            for raw in (False,True):
                self.assertEqual(compare(Toolchain(PLUGIN),a,a,d/'pair',raw=raw)['patchir_diff_lines'],0)
            a.write_text(r'define i32 @f(i32 %"new_\22foo bar\22") { ret i32 %"new_\22foo bar\22" }')
            b.write_text('define i32 @f(i32 %a) { %"foo bar" = add i32 %a, 1\nret i32 %"foo bar" }')
            self.assertGreater(compare(Toolchain(PLUGIN),a,b,d/'pair')['patchir_diff_lines'],0)
