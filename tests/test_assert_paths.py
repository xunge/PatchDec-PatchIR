from pathlib import Path
import tempfile
import unittest
import test_pipeline
from patchir.driver import Toolchain,function_diff

IR='''@condition = private unnamed_addr constant [4 x i8] c"x>0\\00"
@file = private unnamed_addr constant [9 x i8] c"before.c\\00"
@function = private unnamed_addr constant [4 x i8] c"f()\\00"
declare void @__assert_fail(ptr, ptr, i32, ptr)
define void @f() { call void @__assert_fail(ptr @condition, ptr @file, i32 12, ptr @function)
unreachable }
'''

class AssertPathTests(unittest.TestCase):
    def test_filename_only_and_lossless_audit(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);a=d/'a.ll';b=d/'b.ll';a.write_text(IR)
            b.write_text(IR.replace('[9 x i8] c"before.c','[8 x i8] c"after.c'))
            tc=Toolchain(test_pipeline.PLUGIN)
            self.assertEqual(function_diff(tc,a,b,d/'model.diff',audit=d/'audit')['changed_lines'],0)
            self.assertIn('before.c',(d/'audit/before.original.ll').read_text())
            self.assertIn('after.c',(d/'audit/after.pir').read_text())
            function_diff(tc,a,b,d/'lossless.diff',lossless=True,audit=d/'lossless-audit')
            # Filename lives in a global: the lossless function-only slice can
            # be identical, but the authoritative module patch must retain it.
            self.assertIn('before.c',(d/'lossless-audit/patch.diff').read_text())
            self.assertIn('after.c',(d/'lossless-audit/patch.diff').read_text())
            import json
            self.assertEqual(json.loads((d/'lossless-audit/model-policy.json').read_text())['normalized'],[])

    def test_condition_line_signature_and_other_calls_retained(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);a=d/'a.ll';b=d/'b.ll';a.write_text(IR);tc=Toolchain(test_pipeline.PLUGIN)
            for change in [IR.replace('x>0','x<0'),IR.replace('i32 12','i32 13'),IR.replace('c"f()','c"g()')]:
                b.write_text(change)
                self.assertGreater(function_diff(tc,a,b,d/'change.diff')['changed_lines'],0)
            a.write_text(IR.replace('@__assert_fail','@business_log'))
            b.write_text(a.read_text().replace('[9 x i8] c"before.c','[8 x i8] c"after.c'))
            self.assertGreater(function_diff(tc,a,b,d/'other.diff')['changed_lines'],0)

    def test_reused_or_dynamic_filename_is_not_rewritten(self):
        from patchir.driver import normalize
        from patchir.presentation import model_function_text
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);tc=Toolchain(test_pipeline.PLUGIN)
            for text in [IR.replace('ptr @condition, ptr @file','ptr @file, ptr @file'),
                         IR.replace('define void @f()','define void @f(ptr %path)').replace('ptr @condition, ptr @file','ptr @condition, ptr %path')]:
                src=d/'source.ll';src.write_text(text)
                f=normalize(tc,src,d/'out.pir')['analysis']['functions'][0]
                self.assertNotIn('<source-file>',model_function_text(f))

    def test_filename_normalization_is_scoped_to_assert_call(self):
        from patchir.driver import normalize
        from patchir.presentation import model_function_text
        text=IR.replace('define void @f()', 'declare void @log(ptr)\ndefine void @f()').replace('unreachable }','call void @log(ptr @file)\nunreachable }')
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);src=d/'source.ll';src.write_text(text)
            f=normalize(Toolchain(test_pipeline.PLUGIN),src,d/'out.pir')['analysis']['functions'][0]
            view=model_function_text(f)
            self.assertIn('<source-file>',view)
            self.assertIn('call void @log(ptr const.bytes(c"before.c',view)
