import unittest
import test_pipeline

class CleanupTests(unittest.TestCase):
    norm = test_pipeline.PipelineTests.norm

    def test_zero_gep_eliminated_with_origin(self):
        for bound in ('', 'inbounds '):
            ir = 'define ptr @f(ptr %p) { %q = getelementptr '+bound+'{i32,i32}, ptr %p, i32 0, i32 0\nret ptr %q }'
            out, meta = self.norm(ir)
            self.assertNotIn('getelementptr', out)
            self.assertIn('ret ptr %a0', out)
            self.assertTrue(any('getelementptr' in str(o) for o in meta['origins']))

    def test_neutral_integer_operations(self):
        for op, value in (('add',0),('sub',0),('mul',1),('or',0),('xor',0),('and',-1)):
            for operand in ('%x','poison','undef'):
                ir=f'define i32 @f(i32 %x) {{ %v = {op} i32 {operand}, {value}\nret i32 %v }}'
                out,_=self.norm(ir)
                self.assertNotIn(' = '+op+' ',out)
                self.assertIn('ret i32 '+('%a0' if operand=='%x' else operand),out)

    def test_nonidentity_flags_metadata_and_freeze_remain(self):
        out,_=self.norm('define i1 @f(i1 %x) { %v = mul nsw i1 %x, 1\nret i1 %v }')
        self.assertIn('mul nsw i1',out)
        for expr in ('add nsw i32 %x, 1','or disjoint i32 %x, 1',
                     'mul i32 %x, 0','xor i32 %x, %x',
                     'add i32 %x, 0, !annotation !0'):
            out,_=self.norm('define i32 @f(i32 %x) { %v = '+expr+'\nret i32 %v }\n!0 = !{!"keep"}')
            self.assertIn(' = ',out)
        out,_=self.norm('define ptr @f(ptr %p) { %q = getelementptr inbounds [2 x i8], ptr %p, i32 1, i32 -2\nret ptr %q }')
        self.assertIn('getelementptr',out)  # Zero net offset is insufficient.
        out,_=self.norm('define i32 @f() { %x = freeze i32 poison\n%y = freeze i32 poison\n%v = sub i32 %x, %y\nret i32 %v }')
        self.assertEqual(out.count('freeze'),2)

    def test_i1_signed_mul_is_not_an_identity(self):
        for ty in ('i1','i8','i32'):
            for flags in ('nsw','nuw','nsw nuw'):
                out,_=self.norm(f'define {ty} @f({ty} %x) {{ %v = mul {flags} {ty} %x, 1\nret {ty} %v }}')
                if ty=='i1' and 'nsw' in flags:
                    self.assertIn('mul',out)
                else:
                    self.assertNotIn('mul',out)

    def test_metadata_is_not_deleted_by_constant_or_not_folding(self):
        for text in (
            'define i32 @f() { %x = add i32 1, 0, !annotation !0\nret i32 %x }',
            'define i1 @f() { %x = icmp eq i32 1, 1, !annotation !0\nret i1 %x }',
            'define i32 @f(i1 %c) { %n = xor i1 %c, true, !annotation !0\nbr i1 %n, label %a, label %b\na: ret i32 1\nb: ret i32 2 }'):
            out,_=self.norm(text+'\n!0 = !{!"keep"}')
            self.assertIn('!annotation',out)
            self.assertIn('!"keep"',out)
