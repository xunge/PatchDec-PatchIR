import json
from pathlib import Path
import tempfile
import unittest
import test_pipeline
from patchir.driver import Toolchain,function_diff,normalize

class CallAlignmentTests(unittest.TestCase):
    def test_real_moved_calls_keep_results_and_changed_arguments(self):
        fixture=test_pipeline.ROOT/'tests/fixtures/copyaudiodata'
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);tc=Toolchain(test_pipeline.PLUGIN)
            r=function_diff(tc,fixture/'before_clang_o2.ll',fixture/'after_clang_o2.ll',d/'full.diff',audit=d/'audit')
            read=lambda f:json.loads((d/'audit'/f).read_text())
            m=read('alignment.json')['maps']['copyaudiodata']
            for new,old in [('v2_3','v0_3'),('v2_4','v0_4'),('v4_2','v2_2'),('v4_3','v2_3')]:self.assertEqual(m[new],old)
            patch=(d/'full.diff').read_text()
            self.assertNotIn('-  call void @free',patch)
            self.assertIn('@multiplyCheckOverflow',patch)
            self.assertIn('sdiv i32',patch)
            self.assertIn('-  %v2_2 = call i64 @llvm.smin.i64',patch)
            self.assertIn('+  %v2_2 = call i64 @llvm.smin.i64',patch)
            self.assertLess(r['changed_lines'],46)
            for side in ('before','after'):
                normalize(tc,fixture/f'{side}_clang_o2.ll',d/'base.pir');normalize(tc,d/'base.pir',d/'twice.pir')
                normalize(tc,d/'audit'/f'{side}.pir',d/'aligned.pir')
                self.assertEqual((d/'twice.pir').read_bytes(),(d/'aligned.pir').read_bytes())

    def test_call_argument_and_tail_changes_remain_in_native_ir(self):
        old='declare i32 @read_value(i32)\ndefine i32 @f() { %v = tail call i32 @read_value(i32 1)\nret i32 %v }'
        new=old.replace('tail call','call').replace('i32 1)','i32 2)')
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);(d/'a.ll').write_text(old);(d/'b.ll').write_text(new)
            r=function_diff(Toolchain(test_pipeline.PLUGIN),d/'a.ll',d/'b.ll',d/'full.diff',lossless=True)
            self.assertGreater(r['changed_lines'],0)
            patch=(d/'full.diff').read_text()
            self.assertIn('tail call i32 @read_value(i32 1)',patch)
            self.assertIn('call i32 @read_value(i32 2)',patch)

    def test_duplicate_callee_does_not_get_unique_call_anchor(self):
        old='declare i32 @read_value(i32)\ndefine i32 @f() { %v = tail call i32 @read_value(i32 1)\nret i32 %v }'
        new='declare i32 @read_value(i32)\ndefine i32 @f() { %v = call i32 @read_value(i32 2)\n%w = call i32 @read_value(i32 3)\n%sum = add i32 %v, %w\nret i32 %sum }'
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);(d/'a.ll').write_text(old);(d/'b.ll').write_text(new)
            function_diff(Toolchain(test_pipeline.PLUGIN),d/'a.ll',d/'b.ll',d/'full.diff',audit=d/'audit')
            evidence=json.loads((d/'audit/alignment.json').read_text())
            self.assertNotIn('unique direct callee/result type/operand count',json.dumps(evidence))
            self.assertEqual((d/'audit/after.pir').read_text().count('call i32 @read_value'),2)
