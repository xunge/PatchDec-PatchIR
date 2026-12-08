import json
from pathlib import Path
import tempfile
import unittest
import test_pipeline
from patchir.align import prepare, shape
from patchir.driver import Toolchain, normalize, function_diff

FIXTURE = test_pipeline.ROOT/'tests/fixtures/truemotion1_decode_header'

class AlignmentNoiseTests(unittest.TestCase):
    def test_real_phi_region_and_patch_preserved(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td)
            result=function_diff(Toolchain(test_pipeline.PLUGIN),FIXTURE/'before_clang_o2.ll',
                                 FIXTURE/'after_clang_o2.ll',d/'function.diff',audit=d/'audit')
            analysis=lambda name: json.loads((d/'audit'/name).read_text())
            before=next(f for f in analysis('before.pir.json')['functions'] if f['retained'])
            after=next(f for f in analysis('after.unaligned.pir.json')['functions'] if f['retained'])
            header=lambda f: next(b for b in f['regions'] if sum(n['opcode']=='phi' for n in b['instructions'])==8)
            a,b=header(before),header(after)
            mapping=analysis('alignment.json')['maps'][before['name']]
            self.assertEqual(mapping[b['name']],a['name'])
            for x,y in zip(a['instructions'],b['instructions']):
                if x['name']: self.assertEqual(mapping[y['name']],x['name'])
            self.assertLess(result['changed_lines'],80)
            self.assertGreater(result['changed_lines'],0)
            patch=(d/'function.diff').read_text()
            self.assertIn('icmp sle i32',patch)
            old_calls=sum(n['opcode']=='call' for bb in before['regions'] for n in bb['instructions'])
            aligned=next(f for f in analysis('after.pir.json')['functions'] if f['retained'])
            self.assertEqual(sum(n['opcode']=='call' for bb in aligned['regions'] for n in bb['instructions']),old_calls+1)

    def test_phi_order_and_metadata_ids_are_not_matching_identity(self):
        a='''define i32 @f(i1 %c, ptr %p) {
e: br i1 %c, label %left, label %right
left: %a = load i32, ptr %p, !annotation !0
br label %end
right: %b = load i32, ptr %p, !annotation !0
br label %end
end: %result = phi i32 [ %a, %left ], [ 7, %right ]
ret i32 %result
}
!0 = !{!"note"}'''
        b=a.replace('[ %a, %left ], [ 7, %right ]','[ 7, %right ], [ %a, %left ]').replace('%left','%zzz').replace('left:','zzz:')
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);tc=Toolchain(test_pipeline.PLUGIN)
            functions=[]
            for index,text in enumerate((a,b)):
                p=d/f'{index}.ll';p.write_text(text)
                functions.append(prepare(tc.transform(p,d/f'{index}.pir',d/f'{index}.json','patchir-emit')['analysis']['functions'][0]))
            phis=[next(n for bb in f['regions'] for n in bb['instructions'] if n['opcode']=='phi') for f in functions]
            self.assertEqual(shape(phis[0]),shape(phis[1]))
            self.assertEqual(len(phis[0]['phi_incoming']),2)

    def test_private_string_names_do_not_hide_content_edits(self):
        base='@.str = private unnamed_addr constant [4 x i8] c"old\\00"\ndeclare void @log(ptr)\ndefine void @f() { call void @log(ptr @.str)\nret void }'
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);a=d/'a.ll';b=d/'b.ll';a.write_text(base)
            b.write_text(base.replace('@.str','@.str.9'))
            tc=Toolchain(test_pipeline.PLUGIN)
            self.assertEqual(function_diff(tc,a,b,d/'same.diff')['changed_lines'],0)
            b.write_text(base.replace('old','new'))
            self.assertGreater(function_diff(tc,a,b,d/'changed.diff')['changed_lines'],0)
            self.assertIn('const.bytes(c"old', (d/'changed.diff').read_text())
            self.assertIn('const.bytes(c"new', (d/'changed.diff').read_text())

    def test_changed_phi_edges_remain_observable(self):
        import subprocess
        from patchir.driver import compare
        before='''define i32 @f(i1 %c) {
e: br i1 %c, label %left, label %right
left: br label %end
right: br label %end
end: %p = phi i32 [ 3, %left ], [ 7, %right ]
ret i32 %p
}'''
        after=before.replace('[ 3, %left ], [ 7, %right ]','[ 7, %left ], [ 3, %right ]')
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);a=d/'a.ll';b=d/'b.ll';a.write_text(before);b.write_text(after)
            tc=Toolchain(test_pipeline.PLUGIN)
            self.assertGreater(compare(tc,a,b,d/'pair')['patchir_diff_lines'],0)
            for side,expected in (('before',3),('after',7)):
                module=(d/'pair'/f'{side}.pir').read_text()
                executable=d/f'{side}.ll'
                executable.write_text(module+'\ndefine i32 @main() { %r = call i32 @f(i1 true)\nret i32 %r }')
                self.assertEqual(subprocess.run(['lli',str(executable)],capture_output=True,timeout=10).returncode,expected)

    def test_matching_does_not_remove_semantic_metadata(self):
        from patchir.driver import compare
        ir='define i32 @f(ptr %p) { %v = load i32, ptr %p, !range !0\nret i32 %v }\n!0 = !{i32 0, i32 10}'
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);a=d/'a.ll';b=d/'b.ll';a.write_text(ir);b.write_text(ir.replace('i32 10','i32 11'))
            compare(Toolchain(test_pipeline.PLUGIN),a,b,d/'pair')
            patch=(d/'pair/patch.diff').read_text()
            self.assertIn('-!0 = !{i32 0, i32 10}',patch)
            self.assertIn('+!0 = !{i32 0, i32 11}',patch)

    def test_model_does_not_expand_mutable_or_address_significant_globals(self):
        from patchir.presentation import model_function_text
        for qualifier in ('private constant', 'private unnamed_addr global', 'constant'):
            ir=f'@g = {qualifier} [4 x i8] c"abc\\00"\ndefine ptr @f() {{ ret ptr @g }}'
            with tempfile.TemporaryDirectory() as td:
                d=Path(td);p=d/'in.ll';p.write_text(ir)
                f=normalize(Toolchain(test_pipeline.PLUGIN),p,d/'out.pir')['analysis']['functions'][0]
                text=model_function_text(f)
                self.assertNotIn('const.bytes',text)
                self.assertIn('@g',text)
