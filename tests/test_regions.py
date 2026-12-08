import unittest
import test_pipeline

class RegionTests(unittest.TestCase):
    norm=test_pipeline.PipelineTests.norm

    def test_switch_case_permutation(self):
        prefix='define i32 @f(i32 %x) { e: switch i32 %x, label %d [ '
        tail=' ]\na: ret i32 10\nb: ret i32 20\nd: ret i32 30 }'
        a=prefix+'i32 1, label %a i32 2, label %b'+tail
        b=prefix+'i32 2, label %b i32 1, label %a'+tail
        self.assertEqual(self.norm(a)[0],self.norm(b)[0])

    def test_nested_guards_and_added_condition(self):
        a='''define i32 @f(i32 %x, i32 %y) {
e: %c = icmp slt i32 %x, 10
br i1 %c, label %yes, label %no
yes: %z = add i32 %x, %y
ret i32 %z
no: ret i32 -1
}'''
        b=a.replace('yes: %z', 'yes: %d = icmp eq i32 %y, 0\nbr i1 %d, label %no, label %calc\ncalc: %z')
        ao,bo=self.norm(a)[0],self.norm(b)[0]
        self.assertNotEqual(ao,bo)
        self.assertEqual(bo.count('icmp eq'),1)
        self.assertEqual(bo.count('add i32'),1)
        self.assertNotIn('opaque',bo)

    def test_exception_handling(self):
        a='''declare i32 @__gxx_personality_v0(...)
declare i32 @g()
define i32 @f() personality ptr @__gxx_personality_v0 {
e: %v = invoke i32 @g() to label %ok unwind label %bad
ok: ret i32 %v
bad: %lp = landingpad { ptr, i32 } cleanup
resume { ptr, i32 } %lp
}'''
        out,_=self.norm(a)
        self.assertIn('invoke i32 @g()',out)
        self.assertIn('landingpad { ptr, i32 }',out)
        self.assertIn('resume { ptr, i32 }',out)

    def test_memory_alias_order_and_attributes(self):
        a='define i32 @f(ptr %p, ptr %q) { store i32 1, ptr %p\n %x = load i32, ptr %q\nret i32 %x }'
        b='define i32 @f(ptr %p, ptr %q) { %x = load i32, ptr %q\nstore i32 1, ptr %p\nret i32 %x }'
        self.assertNotEqual(self.norm(a)[0],self.norm(b)[0])
        c=a.replace('ptr %q)','ptr noalias %q)')
        self.assertNotEqual(self.norm(a)[0],self.norm(c)[0])

    def test_overflow_constant_is_not_folded(self):
        a='define i8 @f() { %a = add nsw i8 127, 1\nret i8 %a }'
        b=a.replace('add nsw','add')
        self.assertNotEqual(self.norm(a)[0],self.norm(b)[0])
        self.assertIn('add nsw',self.norm(a)[0])

    def test_branch_select_poison_counterexample_retained(self):
        a='define i32 @f(i1 %c) { e: br i1 %c, label %a, label %b\na: br label %j\nb: br label %j\nj: %p = phi i32 [1,%a], [2,%b]\n %r = freeze i32 %p\n ret i32 %r }'
        b='define i32 @f(i1 %c) { %p = select i1 %c, i32 1, i32 2\n %r = freeze i32 %p\n ret i32 %r }'
        self.assertNotEqual(self.norm(a)[0],self.norm(b)[0])

    def test_disjoint_or_preserves_poison(self):
        a='define i8 @f() { %a = or disjoint i8 1, 1\nret i8 %a }'
        b=a.replace('or disjoint','or')
        self.assertNotEqual(self.norm(a)[0],self.norm(b)[0])
        self.assertIn('or disjoint',self.norm(a)[0])

    def test_boolean_negation_branch(self):
        a='define i32 @f(i1 %c) { e: br i1 %c, label %yes, label %no\nyes: ret i32 1\nno: ret i32 2 }'
        b=a.replace('e: br i1 %c, label %yes, label %no','e: %n = xor i1 %c, true\nbr i1 %n, label %no, label %yes')
        self.assertEqual(self.norm(a)[0],self.norm(b)[0])
