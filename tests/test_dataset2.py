import json
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
import test_pipeline
ROOT, PLUGIN = test_pipeline.ROOT, test_pipeline.PLUGIN
from patchir.driver import Toolchain, compare
from patchir.presentation import functions_view

FIXTURE = ROOT/'tests/fixtures/rndis_set_response'

class Dataset2Tests(unittest.TestCase):
    norm = test_pipeline.PipelineTests.norm

    def test_pair_layout_names_and_effects(self):
        with tempfile.TemporaryDirectory() as td:
            for level in range(4):
                d=Path(td)/str(level)
                m=compare(Toolchain(PLUGIN),FIXTURE/f'before_clang_o{level}.ll',
                          FIXTURE/f'after_clang_o{level}.ll',d,'different')
                self.assertTrue(m['patch_detected'])
                self.assertLessEqual(m['patchir_diff_lines'],8 if level==0 else 6)
                self.assertLess(m['patchir_diff_lines'],m['unaligned_patchir_diff_lines'])
                a,b=(d/'before.pir').read_text(),(d/'after.pir').read_text()
                # Everything starting at the preexisting ndis_set call is stable.
                tail=lambda t:t[t.index(' = '+('call' if level==0 else 'tail call')+' i32 @ndis_set'):]
                self.assertEqual(tail(a),tail(b))
                meta=json.loads((d/'after.pir.json').read_text())
                count=sum(len(b['instructions']) for f in meta['functions'] for b in f['regions'])
                view=(d/'after.functions.txt').read_text()
                self.assertEqual(sum(l.startswith('  ') for l in view.splitlines()),count)
                self.assertIn('NOT a complete module',view)
                # Renaming/reordering must not touch any instruction semantics.
                unaligned=json.loads((d/'after.unaligned.pir.json').read_text())
                self.assertEqual(count,sum(len(b['instructions']) for f in unaligned['functions'] for b in f['regions']))

    def test_context_changes_cannot_disappear_from_primary_diff(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td)
            for side,value in (('a',1),('b',2)):
                (d/(side+'.ll')).write_text(f'@g = global i32 {value}\ndefine i32 @f() {{ %v = load i32, ptr @g\nret i32 %v }}')
            m=compare(Toolchain(PLUGIN),d/'a.ll',d/'b.ll',d/'out','different')
            self.assertTrue(m['patch_detected'])
            self.assertEqual((d/'out/functions.diff').read_text(),'')
            self.assertIn('@g', (d/'out/patch.diff').read_text())

    def test_controlled_execution(self):
        # Real dataset IR with external functions defined by controlled stubs.
        # Buffers keep every computed pointer in-bounds; ndis_set does not read
        # the requested length. No execution of uncontrolled external code.
        scenarios=[(64,24,16,False,0),(32,24,0,False,0),
                   (64,24,4294967264,False,-1),(64,24,16,True,0)]
        runs=0
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'run.ll'
            for level in range(4):
                for version in ('before','after'):
                    original=(FIXTURE/f'{version}_clang_o{level}.ll').read_text()
                    normalized=self.norm(original)[0]
                    for length,offset,size,failed,status in scenarios:
                        harness=f'''
@request = global [32 x i32] [i32 0, i32 0, i32 7, i32 0, i32 {size}, i32 {offset}, {', '.join(['i32 0']*26)}]
@response = global [4 x i32] zeroinitializer
@seen = global i32 0
define ptr @rndis_queue_response(ptr %p, i32 %n) {{ ret ptr {'null' if failed else '@response'} }}
define i32 @ndis_set(ptr %p, i32 %oid, ptr %data, i32 %size) {{ store i32 1, ptr @seen\nret i32 {status} }}
define i32 @main() {{
 %r = call i32 @rndis_set_response(ptr null, ptr @request, i32 {length})
 %s = load i32, ptr @seen
 %c = mul i32 %s, 4
 %rr = add i32 %r, 2
 %result = add i32 %rr, %c
 ret i32 %result
}}
'''
                        results=[]
                        for ir in (original,normalized):
                            ir=re.sub(r'^declare .*@(rndis_queue_response|ndis_set)\(.*$', '', ir, flags=re.M)
                            p.write_text(ir+harness)
                            result=subprocess.run(['lli',str(p)],capture_output=True,timeout=10)
                            self.assertFalse(result.stderr,result.stderr.decode())
                            self.assertIn(result.returncode,(1,6))
                            results.append(result.returncode);runs+=1
                        self.assertEqual(*results)
                        expected=1 if failed or (version=='after' and (size>length or offset+8>=length)) else 6
                        self.assertEqual(results[0],expected)
        self.assertEqual(runs,64)
