#!/usr/bin/env python3
"""Real compiler tests of function-only projection and raw instruction preservation."""
import argparse, tempfile, subprocess, re, json
from pathlib import Path
import binary32 as b
import function_only as fo

def main():
    p=argparse.ArgumentParser();p.add_argument('--clang',default='clang-14');p.add_argument('--objdump',default='llvm-objdump-14');p.add_argument('--readelf',default='readelf');p.add_argument('--report');a=p.parse_args()
    cfg={'objdump':a.objdump,'readelf':a.readelf,'timeout':60,'max_bytes':32*1024*1024};results=[]
    with tempfile.TemporaryDirectory(prefix='pd323-binary-') as d:
        root=Path(d);seq=0
        def compile(src,opt='O0',flags=()):
            nonlocal seq
            seq+=1;c=root/f'{seq}.c';o=root/f'{seq}.o';c.write_text(src)
            subprocess.run([a.clang,'-'+opt,'-g','-fPIC',*flags,'-c',str(c),'-o',str(o)],check=True)
            return b.Binary({'function_name':'process','metadata':{'object_before':str(o)}},'before',cfg)
        def strip_annotations(t):return b.ANGLE.sub('',t).rstrip()
        def check(side,asm,m):
            assert asm.startswith('func0:\n') and 'reloc +-' not in asm
            lines=[re.fullmatch(r'  ([0-9a-f]+): (.+)',l) for l in asm.splitlines()];lines=[l for l in lines if l]
            assert len(lines)==len(side.ins)
            for l,i in zip(lines,side.ins):
                assert int(l[1],16)==i['off']
                assert strip_annotations(l[2])==strip_annotations(i['text']),(l[2],i['text'])
            raw_rels=[l.strip() for l in asm.splitlines() if l.strip().startswith('reloc ')]
            assert len(raw_rels)==side.quality['code_relocations']
            assert not re.search(r'^bb\d+:|^\s*data(?:_reloc)? ',asm,re.M)
            expected=[];vis=set(fo.evidence(side)['refs'])|{side.target};vis.update(n for n in fo.evidence(side)['ambiguous_references'] if n in m and side.sym.get(n,{}).get('type')=='NOTYPE')
            for ins in side.ins:
                for off,k,raw,res,typ in ins['raw_relocs']:
                    n,_=fo.expr_name(res);t=ins['text'].split('#',1)[0].strip();direct=bool(b.CONTROL.match(t) and b.DIRECT.fullmatch(t))
                    e=b.Binary.exprmap(res,m) if n in vis and (typ in ('FUNC','IFUNC') or typ=='NOTYPE') else raw
                    expected.append(f'reloc +{off-ins["off"]} {k} {e}')
            assert raw_rels==expected,(raw_rels,expected)
        def paired(x,y):
            m,k,c=fo.pair(x,y,True);aa,qa=fo.render(x,m);bb,qb=fo.render(y,m);check(x,aa,m);check(y,bb,m);return m,aa,bb
        for opt in ('O0','O2'):
            for flags in ((),('-ffunction-sections',)):
                a0=compile('extern int unwanted(int),foo(int),bar(int); int prior(int x){return unwanted(x);} int process(int x){return foo(x)+bar(x);}',opt,flags)
                a1=compile('extern int unwanted2(int),foo(int),baz(int); int prior(int x){return unwanted2(x)+unwanted2(x+1);} int process(int x){return foo(x)+baz(x);}',opt,flags)
                m,aa,bb=paired(a0,a1);assert set(m)=={'process','foo','bar','baz'} and m['foo']=='func1' and 'unwanted' not in aa+bb,(m,aa,bb)
                assert m['bar']!=m['baz'];assert fo.observability(a0,a1)[0]=='instruction_or_relocation_difference';results.append(opt+str(flags)+': scoped function mapping')
                a2=compile('extern int unwanted2(int),foo(int),bar(int); int prior(int x){return unwanted2(x)+unwanted2(x+1);} int process(int x){return foo(x)+bar(x);}',opt,flags)
                paired(a0,a2);assert fo.observability(a0,a2)[0]=='no_instruction_or_relocation_difference';results.append(opt+str(flags)+': unrelated address drift')
            a0=compile('extern int helper(int); int (*fp)(int)=helper; int global=3; int process(int x){return fp(x)+global;}',opt)
            a1=compile('extern int helper(int); int (*fp)(int)=helper; int global=4; int process(int x){return fp(x)+global;}',opt)
            m,aa,bb=paired(a0,a1);assert m=={'process':'func0'},m;assert 'fp' in aa and 'global' in aa;assert fo.observability(a0,a1)[0]=='data_only_change_not_in_input';results.append(opt+': raw global/function-pointer, data-only isolation')
            a0=compile('extern int puts(const char *); int process(int x){return puts("alpha")+x;}',opt)
            a1=compile('extern int puts(const char *); int process(int x){return puts("beta")+x;}',opt)
            m,aa,bb=paired(a0,a1);assert m['puts']=='puts';assert 'alpha' not in aa and 'beta' not in bb;assert fo.observability(a0,a1)[0]=='data_only_change_not_in_input';results.append(opt+': standard library and data visibility')
            a0=compile('extern int helper(int); int (*process(int x))(int){return helper;}',opt)
            m,aa,bb=paired(a0,a0)
            # For undefined NOTYPE GOTPCREL address-only refs, do not guess function identity.
            assert m=={'process':'func0'} or m.get('helper')=='func1';results.append(opt+': address-only conservative classification')
        # A paired, proven function symbol also normalizes its NOTYPE address reference.
        a0=compile('extern int helper(int); int process(int x){return (helper!=0)+x;}')
        # Taking an address must actually survive compiler lowering; force an external pointer consumer.
        a0=compile('extern int helper(int); extern int use(int (*p)(int)); int process(int x){return use(helper)+x;}')
        a1=compile('extern int helper(int); extern int use(int (*p)(int)); int process(int x){return use(helper)+helper(x);}')
        m,aa,bb=paired(a0,a1);assert m.get('helper') and ' helper' not in aa and ' helper' not in bb,(m,aa,bb);results.append('paired callable evidence for NOTYPE address')
        # A real defined local function address can be identified from section-relative relocation.
        a0=compile('static int helper(int x){return x+1;} int (*process(int x))(int){return helper;}')
        m,aa,bb=paired(a0,a0);assert m.get('helper')=='func1',(m,aa);results.append('defined function address')
    result={'passed':len(results),'tests':results};print(json.dumps(result,indent=2));
    if a.report:Path(a.report).write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
