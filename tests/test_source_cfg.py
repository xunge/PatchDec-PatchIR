import unittest
import test_pipeline

class SourceCFGTests(unittest.TestCase):
    norm = test_pipeline.PipelineTests.norm

    def test_return_phi_becomes_early_returns(self):
        a='define i32 @f(i1 %c) { e: br i1 %c, label %a, label %b\na: br label %exit\nb: br label %exit\nexit: %r = phi i32 [1,%a], [2,%b]\nret i32 %r }'
        b='define i32 @f(i1 %c) { e: br i1 %c, label %a, label %b\na: ret i32 1\nb: ret i32 2 }'
        self.assertEqual(self.norm(a)[0],self.norm(b)[0])
        self.assertIn('phi i32',self.norm(a,'patchir-raw')[0])

    def test_empty_forwarder_removed_before_effect(self):
        a='declare void @g()\ndefine void @f(i1 %c) { e: br i1 %c, label %a, label %j\na: br label %j\nj: call void @g()\nret void }'
        out,meta=self.norm(a)
        self.assertEqual(out.count('call void @g()'),1)
        self.assertNotIn('  br label',out)
        # Preserve evaluation of a potentially poison branch condition.
        self.assertIn('br i1',out)

    def test_dead_cast_removed_but_volatile_and_calls_kept(self):
        a='declare i32 @g()\ndefine void @f(ptr %p, i1 %c) { %u = zext i1 %c to i64\n %r = call i32 @g()\n %x = load volatile i32, ptr %p\nret void }'
        out,_=self.norm(a)
        self.assertNotIn('zext',out)
        self.assertIn('call i32 @g()',out)
        self.assertIn('load volatile',out)

    def test_return_exit_with_effect_cannot_be_duplicated(self):
        a='declare void @g()\ndefine i32 @f(i1 %c) { e: br i1 %c, label %a, label %b\na: br label %j\nb: br label %j\nj: %r = phi i32 [1,%a], [2,%b]\ncall void @g()\nret i32 %r }'
        out,_=self.norm(a)
        self.assertEqual(out.count('call void @g()'),1)
        self.assertIn('phi i32',out)

    def test_address_taken_forwarder_preserved(self):
        a='@addr = global ptr blockaddress(@f, %a)\ndefine void @f() { e: br label %a\na: br label %exit\nexit: ret void }'
        out,_=self.norm(a)
        self.assertIn('blockaddress',out)
        self.assertGreaterEqual(out.count(':\n'),2)

    def test_unused_integer_division_keeps_immediate_ub(self):
        for op in ('sdiv','udiv','srem','urem'):
            text=f'define i32 @f(i32 %x) {{ %v = {op} i32 1, %x\n ret i32 0 }}'
            out,_=self.norm(text)
            self.assertIn(op+' i32',out)
            self.assertNotEqual(out,self.norm('define i32 @f(i32 %x) { ret i32 0 }')[0])

    def test_switch_duplicate_edges_preserve_phi_values(self):
        text='''@sink = global i32 0
define i32 @f(i32 %x) {
e: switch i32 %x, label %other [i32 0, label %via i32 1, label %via]
via: br label %join
other: br label %join
join: %p = phi i32 [7,%via], [9,%other]
store volatile i32 %p, ptr @sink
ret i32 %p
}'''
        out,_=self.norm(text)
        self.assertIn('phi i32',out)
        import subprocess
        from pathlib import Path
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'run.ll'
            for ir in (text,out):
                for x,want in ((0,7),(1,7),(2,9)):
                    p.write_text(ir+f'\ndefine i32 @main() {{ %r = call i32 @f(i32 {x})\nret i32 %r }}')
                    result=subprocess.run(['lli',str(p)],capture_output=True,timeout=10)
                    self.assertEqual(result.returncode,want,result.stderr)

    def test_forwarder_self_referential_loop_phi(self):
        text='''define i32 @f(i1 %c) {
e: br label %loop
loop: %p = phi i32 [0,%e], [%p,%back]
br i1 %c, label %exit, label %back
back: br label %loop
exit: ret i32 %p
}'''
        out,meta=self.norm(text)
        self.assertIn('phi i32',out)
        self.assertTrue(any(b['loop_depth'] for b in meta['functions'][0]['regions']))
