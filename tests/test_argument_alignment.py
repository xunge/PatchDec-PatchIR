import json
from pathlib import Path
import tempfile
import unittest
import test_pipeline
from patchir.driver import Toolchain, function_diff

FIXTURE=test_pipeline.ROOT/'tests/fixtures/handle_input_expect_headers'

class ArgumentAlignmentTests(unittest.TestCase):
    def test_inserted_argument_guard_and_split_block(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td)
            result=function_diff(Toolchain(test_pipeline.PLUGIN),FIXTURE/'before_clang_o1.ll',
                FIXTURE/'after_clang_o1.ll',d/'full.diff',audit=d/'audit')
            read=lambda name:json.loads((d/'audit'/name).read_text())
            old=next(f for f in read('before.pir.json')['functions'] if f['retained'])
            new=next(f for f in read('after.unaligned.pir.json')['functions'] if f['retained'])
            mapping=read('alignment.json')['maps'][old['name']]
            self.assertEqual(mapping[new['arguments'][4]['name']],old['arguments'][3]['name'])
            self.assertTrue(mapping[new['arguments'][3]['name']].startswith('new_'))
            nodes=lambda f:[n for b in f['regions'] for n in b['instructions']]
            call=lambda f:next(n for n in nodes(f) if '@h2o_http3_read_frame(' in n['text'])
            a,b=call(old),call(new)
            self.assertEqual(mapping[b['name']],a['name'])
            user=lambda f,n:next(x for x in nodes(f) if x['opcode']=='icmp' and n['uid'] in [r['uid'] for r in x['operand_refs']])
            self.assertEqual(mapping[user(new,b)['name']],user(old,a)['name'])
            assertion=lambda f:next(bb for bb in f['regions'] if any('h2o_linklist_is_linked' in r.get('match_constant','') for n in bb['instructions'] for r in n['operand_refs']))
            self.assertEqual(mapping[assertion(new)['name']],assertion(old)['name'])
            patch=(d/'full.diff').read_text()
            self.assertIn('!in_generator',patch)
            self.assertIn('i32 267',patch)  # line/signature diagnostics remain observable
            self.assertIn('/after.c',(d/'audit/after.pir').read_text())
            self.assertLess(result['changed_lines'],34)
            aligned=next(f for f in read('after.pir.json')['functions'] if f['retained'])
            # The guard remains before the get_conn/read_frame/lifetime block.
            self.assertFalse(any(n['opcode']=='call' for n in aligned['regions'][0]['instructions']))
            self.assertEqual([a['type'] for a in aligned['arguments']],['ptr','ptr','ptr','i32','ptr'])
            self.assertEqual(sum('@__assert_fail(' in n['text'] for n in nodes(old)),1)
            self.assertEqual(sum('@__assert_fail(' in n['text'] for n in nodes(aligned)),2)
            self.assertTrue(any('!in_generator' in r.get('match_constant','')
                for n in aligned['regions'][-1]['instructions'] for r in n['operand_refs']))

    def argument_map(self,a,b):
        from patchir.align import align
        norm=test_pipeline.PipelineTests().norm
        return align(norm(a)[1],norm(b)[1])[0]['f']

    def test_same_type_insertion_uses_operand_roles(self):
        a='define i32 @f(ptr %x, ptr %y) { store i32 9, ptr %x\n %v = load i32, ptr %y\n ret i32 %v }'
        b=a.replace('ptr %x, ptr %y','ptr %z, ptr %x, ptr %y')
        mapping=self.argument_map(a,b)
        self.assertEqual(mapping['a1'],'a0')
        self.assertEqual(mapping['a2'],'a1')
        self.assertTrue(mapping['a0'].startswith('new_'))

    def test_ambiguous_unused_arguments_are_not_guessed(self):
        a='define i32 @f(ptr %x, ptr %y) { ret i32 0 }'
        b=a.replace('ptr %x, ptr %y','ptr %z, ptr %x, ptr %y')
        mapping=self.argument_map(a,b)
        self.assertTrue(all(mapping[f'a{i}'].startswith('new_') for i in range(3)))

    def test_argument_deletion_and_reordering_preserve_positions(self):
        a='define i32 @f(ptr %x, i32 %unused, ptr %y) { store i32 9, ptr %x\n %v = load i32, ptr %y\n ret i32 %v }'
        b=a.replace('ptr %x, i32 %unused, ptr %y','ptr %y, ptr %x')
        mapping=self.argument_map(a,b)
        self.assertEqual(mapping['a0'],'a2')
        self.assertEqual(mapping['a1'],'a0')

    def test_changed_argument_use_still_produces_diff(self):
        a='define i32 @f(ptr %x, ptr %y) { %v = load i32, ptr %x\n ret i32 %v }'
        b=a.replace('load i32, ptr %x','load i32, ptr %y')
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);(d/'a.ll').write_text(a);(d/'b.ll').write_text(b)
            result=function_diff(Toolchain(test_pipeline.PLUGIN),d/'a.ll',d/'b.ll',d/'full.diff')
            self.assertGreater(result['changed_lines'],0)

    def test_deleted_argument_with_changed_call_multiplicity(self):
        before='''declare void @consume(ptr)
declare void @other(ptr)
define void @f(ptr %parser, ptr %text) {
call void @other(ptr %parser)
call void @consume(ptr %text)
call void @consume(ptr %text)
ret void
}'''
        after='''declare void @consume(ptr)
declare void @other(ptr)
define void @f(ptr %text) {
call void @consume(ptr %text)
ret void
}'''
        mapping=self.argument_map(before,after)
        self.assertEqual(mapping['a0'],'a1')
