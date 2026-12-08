import json
from pathlib import Path
import tempfile
import unittest
import test_pipeline
from patchir.driver import Toolchain,function_diff,normalize

class EditedIntegerTests(unittest.TestCase):
    def test_real_extension_edits_do_not_rename_all_users(self):
        fixture=test_pipeline.ROOT/'tests/fixtures/ihex_scan'
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);tc=Toolchain(test_pipeline.PLUGIN)
            result=function_diff(tc,fixture/'before_clang_o1.ll',fixture/'after_clang_o1.ll',d/'full.diff',audit=d/'audit')
            m=json.loads((d/'audit/alignment.json').read_text())['maps']['ihex_scan']
            for name in ['v13_1','v13_2','v13_4','v13_5','v13_27','v18_2','v18_3','v58_0']:self.assertEqual(m[name],name)
            patch=(d/'full.diff').read_text()
            self.assertIn('-  %v13_1 = sext i8',patch)
            self.assertIn('+  %v13_1 = zext i8',patch)
            self.assertIn('+  %v13_2 = shl nuw nsw',patch)
            self.assertNotIn('+  switch',patch)
            self.assertNotIn('+  call void @ihex_bad_byte',patch)
            self.assertLess(result['changed_lines'],62)
            for side in ('before','after'):
                normalize(tc,fixture/f'{side}_clang_o1.ll',d/'base.pir');normalize(tc,d/'base.pir',d/'twice.pir')
                normalize(tc,d/'audit'/f'{side}.pir',d/'aligned.pir')
                self.assertEqual((d/'twice.pir').read_bytes(),(d/'aligned.pir').read_bytes())

    def test_signed_unsigned_extension_behavior_remains_distinct(self):
        import subprocess
        old='define i32 @f(i8 %x) { %v = sext i8 %x to i32\n ret i32 %v }'
        new=old.replace('sext','zext')
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);(d/'a.ll').write_text(old);(d/'b.ll').write_text(new);tc=Toolchain(test_pipeline.PLUGIN)
            r=function_diff(tc,d/'a.ll',d/'b.ll',d/'full.diff',audit=d/'audit')
            self.assertGreater(r['changed_lines'],0)
            for side,text in [('before',old),('after',new)]:
                for value in [0,127,128,255]:
                    expected=value-256 if side=='before' and value>=128 else value
                    main=f'\ndefine i32 @main() {{ %r = call i32 @f(i8 {value})\n %bad = icmp ne i32 %r, {expected}\n %status = zext i1 %bad to i32\n ret i32 %status }}'
                    for form in [text,(d/'audit'/f'{side}.pir').read_text()]:
                        p=d/'execute.ll';p.write_text(form+main)
                        result=subprocess.run(['lli',str(p)],capture_output=True,text=True,timeout=5)
                        self.assertEqual(result.returncode,0,result.stderr)

    def test_overflow_flags_are_not_erased(self):
        old='define i32 @f(i32 %x) { %v = shl i32 %x, 4\nret i32 %v }'
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);(d/'a.ll').write_text(old);(d/'b.ll').write_text(old.replace('shl i32','shl nuw nsw i32'))
            r=function_diff(Toolchain(test_pipeline.PLUGIN),d/'a.ll',d/'b.ll',d/'full.diff')
            self.assertGreater(r['changed_lines'],0)
            patch=(d/'full.diff').read_text()
            self.assertIn('shl i32',patch);self.assertIn('shl nuw nsw i32',patch)
