from pathlib import Path
import subprocess
import tempfile
import unittest
import test_pipeline
from test_pipeline import ROOT

class SemanticTests(unittest.TestCase):
    norm = test_pipeline.PipelineTests.norm
    # Each case targets a different unsafe deletion, pairing or type conversion.
    def test_constant_folding(self):
        a='define i32 @f() { %z = add i32 7, 8\n ret i32 %z }'
        b='define i32 @f() { ret i32 15 }'
        self.assertEqual(self.norm(a)[0],self.norm(b)[0])

    def test_block_split(self):
        a='define i32 @f(i32 %x) { e: br label %tail\ntail: ret i32 %x }'
        b='define i32 @f(i32 %x) { ret i32 %x }'
        self.assertEqual(self.norm(a)[0],self.norm(b)[0])

    def test_commutation(self):
        a='define i32 @f(i32 %a, i32 %b) { %c = add i32 %a, %b\n ret i32 %c }'
        self.assertEqual(self.norm(a)[0], self.norm(a.replace('add i32 %a, %b','add i32 %b, %a'))[0])

    def test_phi_pairing_and_block_order(self):
        prefix='define i32 @f(i1 noundef %c) { e: br i1 %c, label %t, label %f\n'
        a=prefix+'t: br label %join\nf: br label %join\njoin: %p = phi i32 [ 1, %t ], [ 2, %f ]\nret i32 %p }'
        b=prefix+'f: br label %join\nt: br label %join\njoin: %p = phi i32 [ 2, %f ], [ 1, %t ]\nret i32 %p }'
        self.assertEqual(self.norm(a)[0],self.norm(b)[0])
        self.assertNotEqual(self.norm(a)[0],self.norm(a.replace('[ 1, %t ], [ 2, %f ]','[ 2, %t ], [ 1, %f ]'))[0])

    def test_poison_undef_freeze_and_cast(self):
        a='define i32 @f() { %v = freeze i32 poison\n ret i32 %v }'
        b=a.replace('freeze i32 poison','freeze i32 undef')
        self.assertNotEqual(self.norm(a, 'patchir-raw')[0],self.norm(b,'patchir-raw')[0])
        a='define i32 @f(i8 %x) { %v = sext i8 %x to i32\n ret i32 %v }'
        self.assertNotEqual(self.norm(a)[0],self.norm(a.replace('sext','zext'))[0])

    def test_atomic_alias_and_gep(self):
        a='%S = type { i32, [4 x i64] }\ndefine i64 @f(ptr %p) {\n %q = getelementptr inbounds %S, ptr %p, i64 0, i32 1, i64 2\n %x = load atomic i64, ptr %q acquire, align 8\n %z = atomicrmw add ptr %q, i64 1 seq_cst\n fence seq_cst\n ret i64 %x }'
        out,meta=self.norm(a)
        for text in ('getelementptr inbounds','load atomic','atomicrmw','fence seq_cst'):
            self.assertIn(text,out)
        self.assertNotEqual(out,self.norm(a.replace('acquire','monotonic'))[0])
        self.assertTrue(any('memory_clobber' in i for b in meta['functions'][0]['regions'] for i in b['instructions']))
        loads=[i for b in meta['functions'][0]['regions'] for i in b['instructions'] if i['opcode']=='load']
        self.assertEqual(loads[0].get('memory_base'), '%a0')

    def test_intrinsics_and_indirect_call(self):
        a='declare void @llvm.memmove.p0.p0.i64(ptr, ptr, i64, i1 immarg)\ndefine ptr @f(ptr %p, ptr %q, ptr %fn) {\n call void @llvm.memmove.p0.p0.i64(ptr %p, ptr %q, i64 8, i1 true)\n %r = call ptr %fn(ptr %p)\n ret ptr %r }'
        out,_=self.norm(a)
        self.assertIn('call ptr %a2',out)
        self.assertIn('i1 true',out)
        self.assertEqual(out.count('call '),2)

    def test_loop_determinism_and_execution(self):
        ir='''define i32 @f(i32 %n) {
entry: br label %loop
loop:
 %i = phi i32 [0, %entry], [%next, %body]
 %sum = phi i32 [0, %entry], [%s, %body]
 %c = icmp slt i32 %i, %n
 br i1 %c, label %body, label %exit
body:
 %s = add i32 %sum, %i
 %next = add i32 %i, 1
 br label %loop
exit: ret i32 %sum
}
define i32 @main() { %x = call i32 @f(i32 10)
ret i32 %x }
'''
        out,meta=self.norm(ir)
        self.assertEqual(out,self.norm(ir)[0])
        self.assertTrue(any(b['loop_depth'] for b in meta['functions'][0]['regions']))
        with tempfile.TemporaryDirectory() as td:
            a=Path(td)/'a.ll'; b=Path(td)/'b.ll';a.write_text(ir);b.write_text(out)
            for p in (a,b):
                r=subprocess.run(['lli',str(p)],capture_output=True,timeout=10)
                self.assertEqual(r.returncode,45,r.stderr)

    def test_unreachable_and_quoted_strings(self):
        a='@s = private constant [5 x i8] c"a;b\00\00"\ndefine i32 @"a;b"() { e: ret i32 1\ndead: ret i32 2 }'
        out,meta=self.norm(a)
        self.assertIn('c"a;b',out)
        self.assertIn('ret i32 2',out)
        self.assertTrue(any('unreachable' in d for d in meta['diagnostics']))

    def test_guard_change_is_local_and_boundary_execution(self):
        a='define i32 @f(i32 %x) { e: %c = icmp slt i32 %x, 5\n br i1 %c, label %yes, label %no\nyes: %r = add i32 %x, 1\nret i32 %r\nno: ret i32 0 }'
        b=a.replace('%x, 5','%x, 6')
        aa,bb=self.norm(a)[0],self.norm(b)[0]
        self.assertEqual(sum(x!=y for x,y in zip(aa.splitlines(),bb.splitlines())),1)
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'x.ll'
            for ir in (a,aa):
                for x,want in ((4,5),(5,0),(6,0)):
                    p.write_text(ir+f'\ndefine i32 @main() {{ %v = call i32 @f(i32 {x})\nret i32 %v }}')
                    self.assertEqual(subprocess.run(['lli',str(p)],capture_output=True,timeout=10).returncode,want)

    def test_opt_levels(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td); (d/'f.c').write_text('int f(int x) { int y = x + 1; return y; }')
            outputs=[]
            for level in range(4):
                p=subprocess.run(['clang','-S','-emit-llvm',f'-O{level}',str(d/'f.c'),'-o',str(d/'f.ll')],capture_output=True,text=True)
                self.assertEqual(p.returncode,0,p.stderr)
                text,_=self.norm((d/'f.ll').read_text());outputs.append(text)
                self.assertNotIn('alloca',text)
                self.assertIn('add nsw i32',text)
            # Attributes differ across O-levels and must not be silently erased.
            self.assertNotEqual(outputs[0],outputs[1])

if __name__=='__main__': unittest.main()
