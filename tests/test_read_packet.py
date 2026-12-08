import json
from pathlib import Path
import tempfile
import unittest
import test_pipeline
from patchir.driver import Toolchain, function_diff

FIXTURE = test_pipeline.ROOT/'tests/fixtures/read_packet'

class ReadPacketTests(unittest.TestCase):
    def test_error_regions_align_and_shared_cleanup_stays_after_callers(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td)
            result=function_diff(Toolchain(test_pipeline.PLUGIN),FIXTURE/'before_clang_o2.ll',
                                 FIXTURE/'after_clang_o2.ll',d/'function.diff',audit=d/'audit')
            analysis=lambda name: json.loads((d/'audit'/name).read_text())
            before=next(f for f in analysis('before.pir.json')['functions'] if f['retained'])
            after=next(f for f in analysis('after.unaligned.pir.json')['functions'] if f['retained'])
            mapping=analysis('alignment.json')['maps']['read_packet']
            blocks=lambda f:{b['name']:b for b in f['regions']}
            a,b=blocks(before),blocks(after)
            # Same timed_read switch case identifies the corresponding error
            # handler even when its return calculation changes to a switch.
            callers=lambda f:[bb for bb in f['regions'] if any('@timed_read(' in n['text'] for n in bb['instructions'])]
            for old,new in zip(callers(before),callers(after)):
                for x,y in zip(old['successors'],new['successors']):
                    if any('@__errno_location(' in n['text'] for n in a[x]['instructions']):
                        self.assertEqual(mapping[y],x)
                        for left,right in zip(a[x]['instructions'][:2],b[y]['instructions'][:2]):
                            self.assertEqual(mapping[right['name']],left['name'])
            aligned=next(f for f in analysis('after.pir.json')['functions'] if f['retained'])
            cleanup=next(bb for bb in aligned['regions'] if any('@free(' in n['text'] for n in bb['instructions']))
            ranks={bb['name']:i for i,bb in enumerate(aligned['regions'])}
            self.assertGreater(ranks[cleanup['name']],max(ranks[bb['name']] for bb in aligned['regions'] if cleanup['name'] in bb['successors']))
            self.assertEqual(sum('@free(' in n['text'] for bb in aligned['regions'] for n in bb['instructions']),1)
            self.assertTrue(any('store ptr null, ptr @read_packet.tmpbuf' in n['text'] for n in cleanup['instructions']))
            # Preserve multi-edge PHI inputs, rather than deleting duplicates.
            phi=next(n for bb in aligned['regions'] for n in bb['instructions'] if n['opcode']=='phi' and len(n['phi_incoming'])==7)
            self.assertEqual(len(phi['phi_incoming']),7)
            self.assertGreater(result['changed_lines'],0)
            self.assertLess(result['changed_lines'],58)

    def test_controlled_return_free_and_state_regression(self):
        from read_packet_harness import CASES, execute
        with tempfile.TemporaryDirectory() as td:
            d=Path(td)
            function_diff(Toolchain(test_pipeline.PLUGIN),FIXTURE/'before_clang_o2.ll',
                          FIXTURE/'after_clang_o2.ll',d/'function.diff',audit=d/'audit')
            for side in ('before','after'):
                original=(FIXTURE/f'{side}_clang_o2.ll').read_text()
                normalized=(d/'audit'/f'{side}.pir').read_text()
                for case in CASES:
                    with self.subTest(side=side,case=case['name']):
                        expected=execute(original,case,d/'original.ll')
                        actual=execute(normalized,case,d/'normalized.ll')
                        self.assertEqual(actual,expected)
                        self.assertEqual(actual['read_calls'],len(case['reads']))
                        self.assertEqual(actual['first_return'],case['ret'])
                        self.assertEqual(actual['last_return'],case.get('second',case['ret']))
                        self.assertEqual(actual['free_calls'],int(side=='after' and case['cleanup']))
                        if case['cleanup'] and 'second' not in case:
                            self.assertEqual(actual['tmpbuf_pos'],case['tp'])
                            self.assertEqual(actual['len_buf_pos'],case['lp'])
                            if side=='after': self.assertEqual(actual['tmpbuf_class'],0)
                        if case['name']=='fatal_then_retry':
                            self.assertEqual(actual['tmpbuf_pos'],3)
                            self.assertEqual(actual['tmpbuf_class'],2 if side=='after' else 1)
                            self.assertEqual(actual['byte0'],165 if side=='after' else 17)
