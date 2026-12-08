import json
from pathlib import Path
import tempfile
import unittest
import test_pipeline
from patchir.driver import Toolchain, function_diff

FIXTURE=test_pipeline.ROOT/'tests/fixtures/find_fixedlength'

class LoopAlignmentTests(unittest.TestCase):
    def test_real_recursive_patch_and_switch_targets(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td)
            result=function_diff(Toolchain(test_pipeline.PLUGIN),FIXTURE/'before_clang_o1.ll',FIXTURE/'after_clang_o1.ll',d/'full.diff',audit=d/'audit')
            read=lambda name:json.loads((d/'audit'/name).read_text())
            old=next(f for f in read('before.pir.json')['functions'] if f['retained'])
            new=next(f for f in read('after.unaligned.pir.json')['functions'] if f['retained'])
            aligned=next(f for f in read('after.pir.json')['functions'] if f['retained'])
            mapping=read('alignment.json')['maps'][old['name']]
            for i in range(4): self.assertEqual(mapping[new['arguments'][i]['name']],old['arguments'][i]['name'])
            self.assertTrue(mapping[new['arguments'][4]['name']].startswith('new_'))
            for before,after in [('r2','r2'),('r3','r3'),('r20','r26'),('r32','r38')]:
                self.assertEqual(mapping[after],before)
            a=next(b for b in old['regions'] if b['name']=='r3')
            b=next(b for b in new['regions'] if b['name']=='r3')
            for x,y in zip(a['instructions'][:5],b['instructions'][:5]):
                self.assertEqual(mapping[y['name']],x['name'])
            nodes=lambda f:[n for b in f['regions'] for n in b['instructions']]
            # Compare every opcode count; naming cannot delete context checks,
            # stores, lifetime, recursion, PHI edges or the +3 pointer operation.
            from collections import Counter
            self.assertEqual(Counter(n['opcode'] for n in nodes(new)),Counter(n['opcode'] for n in nodes(aligned)))
            aligned_nodes={n['name']:n for n in nodes(aligned) if n['name']}
            rename={v['ref']:'%'+mapping[v['name']] for v in new['arguments']+new['regions']+[n for n in nodes(new) if n['name']]}
            for n in nodes(new):
                if n['opcode']=='phi':
                    expected=Counter((rename.get(p['value']['text'],p['value']['text']),rename[p['block']['text']]) for p in n['phi_incoming'])
                    actual=Counter((p['value']['text'],p['block']['text']) for p in aligned_nodes[mapping[n['name']]]['phi_incoming'])
                    self.assertEqual(actual,expected)
            aligned_blocks={b['name']:b for b in aligned['regions']}
            for bb in new['regions']:
                ab=aligned_blocks[mapping[bb['name']]]
                self.assertEqual(ab['successors'],[mapping[x] for x in bb['successors']])
                self.assertEqual([n['opcode'] for n in ab['instructions']],[n['opcode'] for n in bb['instructions']])
            pointer_phi=aligned_nodes['v3_1']
            self.assertIn(('%new_v24_0','%new_r24'),[(p['value']['text'],p['block']['text']) for p in pointer_phi['phi_incoming']])
            recursion=[n for n in nodes(aligned) if n['opcode']=='call' and n['operand_refs'][-1]['text']=='@find_fixedlength']
            self.assertEqual(len(recursion),2)
            self.assertTrue(all(len(n['operand_refs'])==6 for n in recursion))
            patch=(d/'full.diff').read_text()
            self.assertNotIn('-    i8 19,',patch)
            self.assertNotIn('-    i8 78,',patch)
            self.assertIn('alloca {ptr, ptr}',patch)
            self.assertIn('addr.inbounds(%v18_4, 3)',patch)
            self.assertLess(result['changed_lines'],150)

    def switch_regions(self, text, d, name):
        from patchir.driver import normalize
        from patchir.align import prepare
        p=d/(name+'.ll');p.write_text(text)
        tc=Toolchain(test_pipeline.PLUGIN)
        return prepare(tc.transform(p,d/(name+'.pir'),d/(name+'.json'),'patchir-emit')['analysis']['functions'][0])['regions']

    def test_switch_forwarders_require_entire_case_group(self):
        from patchir.align import extend_edge_pairs
        text='''define i32 @f(i8 %x) {
e: switch i8 %x, label %z [ i8 1, label %a
 i8 2, label %a
 i8 3, label %b ]
a: br label %z
b: br label %z
z: %v = phi i32 [ 10, %a ], [ 20, %b ], [ 30, %e ]
 ret i32 %v
}'''
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);left=self.switch_regions(text,d,'a')
            same=self.switch_regions(text.replace('%a','%renamed').replace('a:','renamed:'),d,'same')
            pairs=[(0,0)];extend_edge_pairs(left,same,pairs)
            names={(left[i]['name'],same[j]['name']) for i,j in pairs}
            self.assertIn(('a','renamed'),names)
            self.assertIn(('b','b'),names)
            changed=self.switch_regions(text.replace('i8 2, label %a','i8 2, label %b'),d,'changed')
            pairs=[(0,0)];extend_edge_pairs(left,changed,pairs)
            self.assertFalse(any(left[i]['name'] in ('a','b') for i,j in pairs))
            # Changed dispatch behavior must still be a textual patch.
            result=function_diff(Toolchain(test_pipeline.PLUGIN),d/'a.ll',d/'changed.ll',d/'patch.diff')
            self.assertGreater(result['changed_lines'],0)

    def test_phi_value_changes_are_not_hidden(self):
        text='''define i32 @f(i1 %c, i32 %x, i32 %y) {
e: br i1 %c, label %a, label %b
a: br label %z
b: br label %z
z: %p = phi i32 [ %x, %a ], [ %y, %b ]
 ret i32 %p
}'''
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);(d/'a.ll').write_text(text)
            (d/'b.ll').write_text(text.replace('[ %y, %b ]','[ 99, %b ]'))
            result=function_diff(Toolchain(test_pipeline.PLUGIN),d/'a.ll',d/'b.ll',d/'patch.diff')
            self.assertGreater(result['changed_lines'],0)
            self.assertIn('99',(d/'patch.diff').read_text())

    def test_real_pointer_advance_and_recursive_context_execution(self):
        import subprocess
        cases=[('advance',None,0,1),('recursion',None,0,0),
               ('first-match',(8,24),0,-1),('second-match',(20,8),0,-1),
               ('no-match',(20,24),0,0)]
        with tempfile.TemporaryDirectory() as td:
            d=Path(td)
            function_diff(Toolchain(test_pipeline.PLUGIN),FIXTURE/'before_clang_o1.ll',FIXTURE/'after_clang_o1.ll',d/'full.diff',audit=d/'audit')
            for name,context,before_result,after_result in cases:
                data=[255]*32
                if name=='advance':
                    # Before resumes at byte 5 (return 0); After advances +3,
                    # processes opcode 43 at byte 8 and then returns length 1.
                    for offset,value in [(3,11),(4,2),(5,6),(8,43),(10,6)]: data[offset]=value
                else:
                    # Opcode 10 references byte 8. Recursion starts at byte 13
                    # and returns 0, unless an existing context records byte 8.
                    for offset,value in [(3,10),(4,8),(6,6),(8,6),(9,0),(13,6)]: data[offset]=value
                literal=''.join('\\'+format(x,'02X') for x in data)
                address=lambda offset:f'getelementptr ([32 x i8], ptr @patchir_test_data, i64 0, i64 {offset})'
                globals=f'\n@patchir_test_data = global [32 x i8] c"{literal}"\n@patchir_test_slot = global ptr @patchir_test_data\n'
                if context:
                    globals+=f'@patchir_test_ctx1 = global {{ptr, ptr}} {{ptr @patchir_test_ctx2, ptr {address(context[0])}}}\n'
                    globals+=f'@patchir_test_ctx2 = global {{ptr, ptr}} {{ptr null, ptr {address(context[1])}}}\n'
                for side,expected in [('before',before_result),('after',after_result)]:
                    extra=(', ptr '+('@patchir_test_ctx1' if context else 'null')) if side=='after' else ''
                    main=f'define i32 @main() {{ %result = call i32 @find_fixedlength(ptr @patchir_test_data, i32 0, i32 1, ptr @patchir_test_slot{extra})\n ret i32 %result\n}}\n'
                    for form,source in [('original',FIXTURE/f'{side}_clang_o1.ll'),('aligned',d/'audit'/f'{side}.pir')]:
                        with self.subTest(case=name,side=side,form=form):
                            target=d/'execute.ll';target.write_text(source.read_text()+globals+main)
                            p=subprocess.run(['lli',str(target)],capture_output=True,text=True,timeout=5)
                            self.assertEqual(p.returncode,expected%256,p.stderr)

    def test_switch_return_to_shared_cleanup_keeps_effects(self):
        old="""declare void @cleanup()
define i32 @f(i8 %x) {
e: switch i8 %x, label %z [ i8 1, label %a
 i8 2, label %b ]
a: ret i32 10
b: ret i32 20
z: ret i32 30
}"""
        new="""declare void @cleanup()
define i32 @f(i8 %x) {
e: switch i8 %x, label %z [ i8 1, label %a
 i8 2, label %b ]
a: br label %z
b: br label %z
z: %v = phi i32 [ 10, %a ], [ 20, %b ], [ 30, %e ]
 call void @cleanup()
 ret i32 %v
}"""
        from patchir.align import extend_edge_pairs
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);left=self.switch_regions(old,d,'old');right=self.switch_regions(new,d,'new')
            pairs=[(0,0)];extend_edge_pairs(left,right,pairs)
            names={(left[i]['name'],right[j]['name']) for i,j in pairs}
            self.assertIn(('a','a'),names);self.assertIn(('b','b'),names)
            result=function_diff(Toolchain(test_pipeline.PLUGIN),d/'old.ll',d/'new.ll',d/'patch.diff')
            self.assertGreater(result['changed_lines'],0)
            self.assertIn('+  call void @cleanup()', (d/'patch.diff').read_text())
