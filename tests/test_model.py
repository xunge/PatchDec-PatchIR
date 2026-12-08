import unittest
import test_pipeline
from patchir.presentation import model_function_text

class ModelTests(unittest.TestCase):
    norm=test_pipeline.PipelineTests.norm
    def model(self,text):
        _,meta=self.norm(text)
        return model_function_text(meta['functions'][0])

    def test_field_read_layout_no_source_names_or_metadata(self):
        text='''%struct.Secret = type { i8, i32 }
define i32 @f(ptr noundef %p) {
 %g = getelementptr inbounds %struct.Secret, ptr %p, i32 0, i32 1
 %v = load i32, ptr %g, align 4, !annotation !0
 ret i32 %v
}
!0 = !{!"private"}'''
        out=self.model(text)
        self.assertIn('load i32, addr.inbounds(%a0, 4)',out)
        for s in ('Secret','getelementptr','!annotation','noundef','align 4'):
            self.assertNotIn(s,out)
        self.assertEqual(out,self.model(text.replace('Secret','OtherName')))
        self.assertIn('addr.inbounds(%a0, 1)',self.model(text.replace('{ i8, i32 }','<{ i8, i32 }>')))

    def test_volatile_atomic_and_musttail_kept(self):
        text='define i32 @f(ptr %p) { %x = load atomic volatile i32, ptr %p seq_cst, align 4\nret i32 %x }'
        out=self.model(text)
        for word in ('atomic','volatile','seq_cst','align 4'): self.assertIn(word,out)
        text='declare i32 @g(i32)\ndefine i32 @f(i32 %x) { %v = musttail call i32 @g(i32 %x)\nret i32 %v }'
        self.assertIn('musttail',self.model(text))
        self.assertNotIn('tail call',self.model(text.replace('musttail','tail')))

    def test_shared_gep_not_duplicated_and_dynamic_not_folded(self):
        text='define i32 @f(ptr %p, i64 %idx) { %g = getelementptr i32, ptr %p, i64 %idx\n %a = load volatile i32, ptr %g\n %b = load volatile i32, ptr %g\n %r = add i32 %a, %b\nret i32 %r }'
        out=self.model(text)
        self.assertEqual(out.count('getelementptr'),1)
        self.assertEqual(out.count('load volatile'),2)

    def test_flags_nondefault_address_space_and_call_attrs(self):
        text='''declare i32 @g(i32) nounwind
define i32 @f(ptr addrspace(1) %p, i32 %x) {
 %g = getelementptr inbounds {i8, i32}, ptr addrspace(1) %p, i32 0, i32 1
 %v = load i32, ptr addrspace(1) %g, align 4
 %a = add nuw nsw i32 %v, %x
 %r = tail call i32 @g(i32 noundef %a) nounwind
 ret i32 %r
}'''
        out=self.model(text)
        for s in ('as=1','addrspace(1)','add nuw nsw'): self.assertIn(s,out)
        for s in ('#-1','noundef','tail call','align 4'): self.assertNotIn(s,out)

    def test_dynamic_named_struct_has_layout_not_name(self):
        out=self.model('%struct.Private = type {i32, i64}\ndefine ptr @f(ptr %p, i64 %x) { %g = getelementptr %struct.Private, ptr %p, i64 %x, i32 1\nret ptr %g }')
        self.assertNotIn('Private',out)
        self.assertIn('{i32, i64}',out)

    def test_nonadjacent_gep_does_not_move_memory_effects(self):
        out=self.model('declare void @g()\ndefine i32 @f(ptr %p) { %a = getelementptr {i32,i32}, ptr %p, i32 0, i32 1\ncall void @g()\n%x = load i32, ptr %a\nret i32 %x }')
        self.assertIn('addr(%a0, 4)',out)
        self.assertNotIn('load i32, addr(',out)
        self.assertLess(out.index('call'),out.index('load'))

    def test_compact_defaults_and_negative_offset(self):
        out=self.model('define i32 @f(ptr %p) { %a = getelementptr i32, ptr %p, i64 -1\n%x = load i32, ptr %a\nret i32 %x }')
        self.assertIn('load i32, addr(%a0, -4)',out)
        for token in ('read ', 'byte_offset=', 'index_bits=', 'as=0'):
            self.assertNotIn(token,out)

    def test_nondefault_index_width_preserved(self):
        for layout,ptr,idx,expected in (
            ('e-p:32:32','ptr','i32','addr(%a0, 4, index_bits=32)'),
            ('e-p:64:64-p1:64:64:64:32','ptr addrspace(1)','i32','addr(%a0, 4, index_bits=32, as=1)')):
            text=f'target datalayout = "{layout}"\ndefine i32 @f({ptr} %p) {{ %a = getelementptr i32, {ptr} %p, {idx} 1\n%x = load i32, {ptr} %a\nret i32 %x }}'
            self.assertIn('load i32, '+expected,self.model(text))
