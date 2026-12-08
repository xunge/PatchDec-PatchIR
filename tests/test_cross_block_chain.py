import json
from pathlib import Path
import tempfile
import unittest
import test_pipeline
from patchir.driver import Toolchain,function_diff,normalize

class CrossBlockChainTests(unittest.TestCase):
    def test_moved_chain_keeps_names_and_guard_stays_new(self):
        fixture=test_pipeline.ROOT/'tests/fixtures/read_rle_image'
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);tc=Toolchain(test_pipeline.PLUGIN)
            result=function_diff(tc,fixture/'before_clang_o2.ll',fixture/'after_clang_o2.ll',d/'full.diff',audit=d/'audit')
            read=lambda file:json.loads((d/'audit'/file).read_text())
            mapping=read('alignment.json')['maps']['ReadRLEImage']
            for old,new in [('v130_4','v135_0'),('v130_14','v135_1'),('v130_15','v135_2'),('v130_16','v135_3'),('v130_17','v135_4')]:
                self.assertEqual(mapping[new],old)
            self.assertTrue(mapping['v131_13'].startswith('new_'))
            patch=(d/'full.diff').read_text()
            self.assertIn('icmp slt i64 %v130_13, 0',patch)
            self.assertNotIn('+  %v132_1 =',patch)
            self.assertLess(result['changed_lines'],44)
            # Compare executable graphs after erasing only presentation names.
            for side in ('before','after'):
                normalize(tc,fixture/f'{side}_clang_o2.ll',d/'base.pir')
                normalize(tc,d/'base.pir',d/'base2.pir')
                normalize(tc,d/'audit'/f'{side}.pir',d/'aligned.pir')
                self.assertEqual((d/'base2.pir').read_bytes(),(d/'aligned.pir').read_bytes())
