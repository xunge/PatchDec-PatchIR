#!/usr/bin/env python3
"""Reproducible built-in corpus; execution restricted to our generated programs."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from patchir.driver import Toolchain, batch, normalize, write_json


def evaluate(output, plugin, opt='opt', clang='clang', lli='lli'):
    output=output.resolve(); src=output/'corpus'; src.mkdir(parents=True,exist_ok=True)
    tc=Toolchain(plugin,opt);tc.check(); cases=[]
    def add(name,a,b,label,optimization=False):
        (src/f'{name}.before.ll').write_text(a)
        (src/f'{name}.after.ll').write_text(b)
        cases.append({'id':name,'before':f'{name}.before.ll','after':f'{name}.after.ll',
                      'label':label,'optimization_pair':optimization})
    base=(ROOT/'examples/before.ll').read_text()
    changed=(ROOT/'examples/after.ll').read_text()
    add('boundary',base,changed,'different')
    add('identical',base,base,'equivalent')
    add('rename',base,base.replace('%x','%argument').replace('%ok','%condition').replace('%result','%answer'),'equivalent')
    add('inversion',base,base.replace('slt','sge').replace('label %accept, label %reject','label %reject, label %accept'),'equivalent')
    add('return',base,base.replace('ret i32 0','ret i32 -1'),'different')
    add('guard_add',base,base.replace('accept:\n','accept:\n  %extra = icmp eq i32 %x, 0\n  br i1 %extra, label %reject, label %work\nwork:\n'),'different')
    add('guard_remove',base.replace('accept:\n','accept:\n  %extra = icmp eq i32 %x, 0\n  br i1 %extra, label %reject, label %work\nwork:\n'),base,'different')
    arith='define i32 @f(i32 %x) { %a = add i32 %x, 1\n ret i32 %a }'
    add('overflow_flag',arith,arith.replace('add i32','add nsw i32'),'different')
    add('commute',arith,arith.replace('%x, 1','1, %x'),'equivalent')
    add('constant','define i32 @f() { %x = add i32 1, 2\nret i32 %x }','define i32 @f() { ret i32 3 }','equivalent')
    add('ssa','define i32 @f(i32 %x) { %p = alloca i32\nstore i32 %x, ptr %p\n%v = load i32, ptr %p\nret i32 %v }','define i32 @f(i32 %x) { ret i32 %x }','equivalent')
    mem='define i32 @f(ptr %p) { %v = load volatile i32, ptr %p\nret i32 %v }'
    add('volatile',mem,mem.replace('load volatile','load'),'different')
    call='declare i32 @a(i32)\ndeclare i32 @b(i32)\ndefine i32 @f(i32 %x) { %r = call i32 @a(i32 %x)\nret i32 %r }'
    add('callee',call,call.replace('call i32 @a','call i32 @b'),'different')
    # A deliberate known residual: no unsafe attempt to force phi/select collapse.
    diamond='define i32 @f(i1 noundef %c) { e: br i1 %c, label %a, label %b\na: br label %j\nb: br label %j\nj: %p = phi i32 [1,%a], [2,%b]\nret i32 %p }'
    select='define i32 @f(i1 noundef %c) { %p = select i1 %c, i32 1, i32 2\nret i32 %p }'
    add('phi_select_residual',diamond,select,'equivalent')
    c=src/'levels.c';c.write_text('int f(int x) { int y = x + 1; return y; }\n')
    levels=[]
    for level in range(4):
        out=src/f'O{level}.ll'
        subprocess.run([clang,'-S','-emit-llvm',f'-O{level}',str(c),'-o',str(out)],check=True,capture_output=True)
        levels.append(out.read_text())
    for i in range(4):
        for j in range(i+1,4): add(f'O{i}_O{j}',levels[i],levels[j],'equivalent',True)
    write_json(src/'manifest.json',cases)
    report=batch(tc,src/'manifest.json',output/'pairs')
    # Independent literal oracle, both original and PIR checked. This intentionally
    # does not execute arbitrary manifest inputs or claim whole-program proof.
    checks=[]
    for version,ir,expected in [('before',base,[(-1,0),(0,1),(4,5),(5,0),(6,0)]),
                                ('after',changed,[(-1,0),(0,1),(4,5),(5,6),(6,0)])]:
        source=src/f'oracle-{version}.ll';source.write_text(ir)
        pir=src/f'oracle-{version}.pir';normalize(tc,source,pir)
        for kind,path in [('llvm',source),('patchir',pir)]:
            for argument,want in expected:
                executable=src/'execute.ll'
                executable.write_text(path.read_text()+f'\ndefine i32 @main() {{ %v = call i32 @f(i32 {argument})\nret i32 %v }}\n')
                p=subprocess.run([lli,str(executable)],capture_output=True,timeout=10)
                checks.append({'version':version,'representation':kind,'input':argument,
                               'expected_exit':want,'observed_exit':p.returncode,'passed':p.returncode==want})
    report['bounded_execution']={'checks':checks,'passed':sum(c['passed'] for c in checks),
        'total':len(checks),'rate':sum(c['passed'] for c in checks)/len(checks),
        'scope':'built-in boundary program, finite inputs; not a general proof'}
    report['environment']={'opt':subprocess.run([opt,'--version'],capture_output=True,text=True).stdout.splitlines()[0],
                           'python':sys.version.split()[0]}
    write_json(output/'report.json',report)
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('-o','--output',type=Path,default=ROOT/'results')
    p.add_argument('--plugin',type=Path,default=ROOT/'build/PatchIR.so')
    p.add_argument('--opt',default='opt');p.add_argument('--clang',default='clang');p.add_argument('--lli',default='lli')
    a=p.parse_args(); r=evaluate(a.output,a.plugin,a.opt,a.clang,a.lli)
    print(json.dumps({k:v for k,v in r.items() if k not in ('cases','bounded_execution')},indent=2))
    print(f"Bounded execution: {r['bounded_execution']['passed']}/{r['bounded_execution']['total']}")
    sys.exit(1 if r['failed'] or r['bounded_execution']['rate']!=1 else 0)
