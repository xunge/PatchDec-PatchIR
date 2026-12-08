import json
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from patchir.driver import Toolchain,compare,normalize
from test_pipeline import PLUGIN,ROOT

FIX=ROOT/'tests/fixtures/rndis_query_response'

class Dataset1Tests(unittest.TestCase):
    def test_guard_patch_is_local(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);tc=Toolchain(PLUGIN)
            result=compare(tc,FIX/'before_clang_o0.ll',FIX/'after_clang_o0.ll',d/'out')
            a=(d/'out/before.pir').read_text();b=(d/'out/after.pir').read_text()
            # The whole response-construction tail must remain identical.
            marker=' = call i32 @ndis_query('
            self.assertEqual(a[a.index(marker):],b[b.index(marker):])
            self.assertLessEqual(result['patchir_diff_lines'],16)
            # Addition/check survive even though short-circuiting moves their block.
            self.assertIn('%v0_8 = add i32',b)

    def test_input_constant_return_is_explicitly_reported(self):
        with tempfile.TemporaryDirectory() as td:
            for o in (1,2,3):
                for version in ('before','after'):
                    r=normalize(Toolchain(PLUGIN),FIX/f'{version}_clang_o{o}.ll',Path(td)/'out.pir')
                    observed=r['analysis'].get('input_observations',{})
                    self.assertIn('rndis_query_response',observed.get('constant_return_only',{}))
                    self.assertEqual(observed['constant_return_only']['rndis_query_response'],'1')

    def test_guard_execution_instrumented_without_stubs_erasing_signal(self):
        # Dataset stubs return constants. Instrument only ndis_query in a test
        # copy to observe whether guards allow the call; never modify fixtures.
        cases=[(0,0,8,1,0),(8,0,16,1,0),(8,1,16,0,0),
               (8,1,17,1,1),(0,20,16,0,0),(0,0,16,1,1)]
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);tc=Toolchain(PLUGIN)
            for index,(off,length,n,bwant,awant) in enumerate(cases):
                for version,want in (('before',bwant),('after',awant)):
                    text=(FIX/f'{version}_clang_o0.ll').read_text()
                    text,count=re.subn(r'(define internal i32 @ndis_query\([^\n]*\{)[^}]*}',
                                      r'\1\nstore i32 1, ptr @entered\nret i32 0\n}',text)
                    self.assertEqual(count,1)
                    text+=f'''\n@entered = global i32 0
@msg = global [6 x i32] [i32 0, i32 0, i32 0, i32 0, i32 {length}, i32 {off}]
define i32 @main() {{
 %r = call i32 @rndis_query_response(ptr null, ptr @msg, i32 {n})
 %observed = load i32, ptr @entered
 ret i32 %observed
}}
'''
                    src=d/'source.ll';src.write_text(text);out=d/'out.pir'
                    normalize(tc,src,out)
                    for path in (src,out):
                        p=subprocess.run(['lli',str(path)],capture_output=True,timeout=10)
                        self.assertEqual(p.returncode,want,(index,version,str(path),p.stderr))

    def test_same_build_dataset_runner(self):
        import sys
        with tempfile.TemporaryDirectory() as td:
            p=subprocess.run([sys.executable,str(ROOT/'scripts/evaluate_dataset.py'),str(FIX),'-o',str(Path(td)/'out'),'--plugin',str(PLUGIN)],capture_output=True,text=True)
            self.assertEqual(p.returncode,0,p.stderr)
            r=json.loads((Path(td)/'out/report.json').read_text())
            self.assertEqual(len(r['pairs']),4)
            self.assertTrue(all(x['same_build'] for x in r['pairs']))
            self.assertTrue(all(x['self_diff_lines']==0 for x in r['pairs']))
            self.assertTrue(all(x['repeat_deterministic'] for x in r['pairs']))
            self.assertEqual([x['optimization'] for x in r['pairs']],['O0','O1','O2','O3'])
            self.assertEqual(len(r['information_loss_candidates']),3)

    def test_runner_preflights_resolved_input_aliases(self):
        import sys
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);src=d/'inputs';out=d/'out';src.mkdir();out.mkdir()
            case=out/'clang-o0';case.mkdir()
            victim=case/'before.pir';original='define i32 @f() { ret i32 99 }';victim.write_text(original)
            for version in ('before','after'):
                (src/f'{version}_clang_o0.ll').write_text('define i32 @f() { ret i32 1 }')
            (src/'before_clang_o1.ll').symlink_to(victim)
            (src/'after_clang_o1.ll').write_text(original)
            p=subprocess.run([sys.executable,str(ROOT/'scripts/evaluate_dataset.py'),str(src),'-o',str(out),'--plugin',str(PLUGIN)],capture_output=True,text=True)
            self.assertNotEqual(p.returncode,0)
            self.assertEqual(victim.read_text(),original)
