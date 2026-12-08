#!/usr/bin/env python3
"""Real ELF regression suite: no generated target program is executed."""
import argparse, json, re, subprocess, tempfile
from pathlib import Path
import binary32 as b
import filter_normalize_patchdec_v3_2_3 as norm

def main():
    p=argparse.ArgumentParser();p.add_argument('--clang',default='clang-14');p.add_argument('--objdump',default='llvm-objdump-14');p.add_argument('--readelf',default='readelf');p.add_argument('--report');a=p.parse_args()
    cfg={'objdump':a.objdump,'readelf':a.readelf,'timeout':60,'max_bytes':32*1024*1024};results=[]
    with tempfile.TemporaryDirectory(prefix='patchdec-v322-binary-') as d:
        d=Path(d);seq=0
        def compile(src,opt='O0',flags=()):
            nonlocal seq
            seq+=1;c=d/f'{seq}.c';o=d/f'{seq}.o';c.write_text(src)
            subprocess.run([a.clang,'-'+opt,'-g','-fPIC',*flags,'-c',str(c),'-o',str(o)],check=True)
            row={'function_name':'process','metadata':{'object_before':str(o)}};return b.Binary(row,'before',cfg)
        def paired(x,y):
            m,_,_=b.pair(x,y,True);aa,bb,blocks=b.render_pair(x,y,m)
            for side,asm in ((x,aa),(y,bb)):
                assert side.quality['instruction_bytes_verified'] and not side.quality['negative_relative_relocation'] and not side.quality['relocation_out_of_function']
                assert not re.search(r'reloc \+-',asm),asm
                labels=set(re.findall(r'^bb(\d+):$',asm,re.M));assert len(labels)==len(side.blocks)
                assert set(re.findall(r'<bb(\d+)>',asm))<=labels
                for ins in side.ins:
                    for off,_,_ in ins['relocs']:assert side.base<=ins['off']<=off<ins['end']<=side.end
            return m,aa,bb,blocks
        for opt in ('O0','O2'):
            for extra in ((),('-ffunction-sections','-fdata-sections')):
                before='extern int unrelated1(int); extern int wanted(int); int prior(int x){return unrelated1(x);} int process(int x){return wanted(x)+1;}'
                after='extern int unrelated2(int); extern int wanted(int); int prior(int x){return unrelated2(x)+unrelated2(x+1)+42;} int process(int x){return wanted(x)+1;}'
                x=compile(before,opt,extra);y=compile(after,opt,extra);m,aa,bb,_=paired(x,y)
                assert 'unrelated1' not in m and 'unrelated2' not in m and 'wanted' in m,(m,aa,bb)
                assert aa==bb,(aa,bb)
                assert norm.binary_observability(x,y,aa,bb,{})=='no_instruction_or_relocation_difference'
                if not extra:assert x.quality['ignored_other_function_relocations']>0 and y.quality['ignored_other_function_relocations']>0
                results.append({'case':'unrelated_function_relocation_and_layout_change','opt':opt,'function_sections':bool(extra),'ignored':x.quality['ignored_other_function_relocations']+y.quality['ignored_other_function_relocations'],'pass':True})
                z=compile(after.replace('wanted(x)+1','wanted(x)+2'),opt,extra)
                m,aa,bb,_=paired(x,z);assert aa!=bb and set(m)=={'process','wanted'},(m,aa,bb)
                results.append({'case':'nonempty_target_patch_excludes_neighbor_symbols','opt':opt,'function_sections':bool(extra),'pass':True})
            common='extern int unrelated(int);int other(int x){return unrelated(x);} static int f(int x){return x+1;} static int g(int x){return x+2;} '
            # Externally mutable function pointer prevents optimizer from folding calls.
            x=compile(common+'int (*fp)(int)=f; int process(int x){return fp(x);}',opt)
            y=compile(common+'int (*fp)(int)=g; int process(int x){return fp(x);}',opt)
            m,aa,bb,_=paired(x,y);assert 'unrelated' not in m and 'fp' in m,(m,aa,bb)
            # PIC may address the public object through GOT; use a volatile static
            # pointer for an in-unit section-relative initializer assertion.
            x=compile(common+'static int (*volatile fp)(int)=f; int process(int x){return fp(x);}',opt)
            y=compile(common+'static int (*volatile fp)(int)=g; int process(int x){return fp(x);}',opt)
            m,aa,bb,_=paired(x,y);assert 'unrelated' not in m and 'fp' in m and 'data_reloc' in aa and 'data_reloc' in bb,(m,aa,bb)
            assert aa!=bb,(aa,bb);assert m['fp'].startswith('fptr'),m
            results.append({'case':'section_relative_function_pointer_initializer_change','opt':opt,'pass':True})
            x=compile('static volatile int otherdata=17;int prior(void){return otherdata;} static volatile int targetdata=31;int process(int n){return targetdata+n+1;}',opt)
            y=compile('static volatile int otherdata=18;int prior(void){return otherdata;} static volatile int targetdata=31;int process(int n){return targetdata+n+2;}',opt)
            m,aa,bb,_=paired(x,y);assert 'targetdata' in m and 'otherdata' not in m and '1f000000' in aa and '1f000000' in bb,(m,aa,bb)
            results.append({'case':'nonzero_section_addend_object_resolution','opt':opt,'pass':True})
            x=compile('extern int sink(const char*); int process(int x){return sink("alpha")+x;}',opt)
            y=compile('extern int sink(const char*); int process(int x){return sink("beta")+x;}',opt)
            m,aa,bb,_=paired(x,y);assert aa!=bb and 'data ' in aa and 'data ' in bb,(aa,bb)
            assert '616c70686100' in aa and '6265746100' in bb,(aa,bb)
            results.append({'case':'readonly_string_content_change','opt':opt,'pass':True})
            x=compile('extern int f(int);extern int g(int); int process(int x){if(x>3)return f(x);return g(x);}',opt)
            y=compile('extern int f(int);extern int g(int); int process(int x){if(x>3)return f(x+2);return g(x);}',opt)
            m,aa,bb,blocks=paired(x,y);assert blocks['before_blocks']>=2 and blocks['after_blocks']>=2;assert aa!=bb
            results.append({'case':'real_basic_blocks_and_branch_target_binding','opt':opt,'pass':True,'blocks':blocks})
        # Force a real relocation to straddle the target instruction; fail closed.
        x=compile('extern int wanted(int); int process(int x){return wanted(x);}')
        e=b.ELFData(x.path,None,cfg['max_bytes']);section=e.sym['process']['section'];r=e.relocs[section][0];relsec=e.sections[r['relocation_section']];raw=bytearray(e.data);import struct
        struct.pack_into('<Q',raw,relsec['off'],x.end-1);bad=d/'corrupt.o';bad.write_bytes(raw)
        try:b.Binary({'function_name':'process','metadata':{'object_before':str(bad)}},'before',cfg)
        except ValueError as err:results.append({'case':'corrupt_relocation_rejected','pass':True,'reason':str(err)})
        else:raise AssertionError('corrupt relocation accepted')
    report={'compiler':subprocess.check_output([a.clang,'--version'],text=True).splitlines()[0],'tests':results,'passed':len(results)};print(json.dumps(report,indent=2))
    if a.report:Path(a.report).write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
