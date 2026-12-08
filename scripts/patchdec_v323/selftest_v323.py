#!/usr/bin/env python3
"""Synthetic real-Clang/ELF regression tests; no generated program is run."""
import argparse,json,subprocess,sys,tempfile,shutil,sqlite3
from pathlib import Path

def main():
    p=argparse.ArgumentParser();p.add_argument('--clang',default='clang-14');p.add_argument('--objdump',default='llvm-objdump-14');p.add_argument('--clang-format');p.add_argument('--libclang');p.add_argument('--keep-fixture');p.add_argument('--jobs',type=int,default=1);p.add_argument('--only',nargs='+');a=p.parse_args();clang=shutil.which(a.clang)
    here=Path(__file__).resolve().parent;cap=here/'patchdec_context_v31.py';norm=here/'filter_normalize_patchdec_v3_2_3.py'
    d=Path(a.keep_fixture).resolve() if a.keep_fixture else Path(tempfile.mkdtemp(prefix='patchdec-v323-selftest-'))
    if a.keep_fixture:d.mkdir(parents=True,exist_ok=False)
    try:
        (d/'repos').mkdir();(d/'config.yaml').write_text('root: workspace\ntoolchain:\n  clang: clang\nbuild:\n  keep_units: false\n  compile_timeout: 120\n')
        def run(script,*args,check=True):return subprocess.run([sys.executable,str(script),*map(str,args)],check=check)
        run(cap,'setup','--config',d/'config.yaml','--root',d/'workspace','--git-root',d/'repos','--out-config',d/'config31.yaml','--real-clang',clang)
        store=d/'workspace/cache/contexts_v31';wrapper=d/'workspace/clang-context-v31';rows=[];raw=d/'dataset';raw.mkdir();art=d/'artifacts';art.mkdir()
        common='typedef unsigned short U16; typedef unsigned long Size; typedef struct {int x; int y;} Item; struct Other {long y; int z;}; enum E { BASE=4, LIMIT=8 }; extern int helper(int); extern int total; extern int printf(const char *, ...);\n#define LOG_UNUSED() if(0) printf("%s:%d",__FILE__,__LINE__)\n'
        fixtures={
          'rename':(common,'int process(Item *p, U16 n) { Size len=0; LOG_UNUSED(); ((void)(0)); len=n+BASE; return helper(p->y)+total+len+(1<<3); }',common,'int process(Item *p, U16 const count) { Size length=0; LOG_UNUSED(); ((void)(0)); length=count+BASE; return helper(p->y)+total+length+(1<<4); }'),
          'designated':(common,'int process(Item *p, U16 n) { struct Other v={.y=3,.z=2}; return p->y+v.y+n; }',common,'int process(Item *p, U16 n) { struct Other v={.y=4,.z=2}; return p->y+v.y+n; }'),
          'typedef_only':(common+'typedef Size Alias;\n','int process(Item *p,U16 n) { Alias z=n; return p->x+z; }',common+'typedef Size Alias;\n','int process(Item *p,U16 n) { Size z=n; return p->x+z; }'),
          'insertarg':(common,'int process(Item *p,U16 n){return helper(n)+p->y;}',common,'int process(int extra,Item *p,U16 n){return helper(n)+p->y+extra;}'),
          'localtype':(common,'int process(Item *p,U16 n){typedef int Local; struct S {Local m;}; struct S s={.m=1};return s.m+p->x+n;}',common,'int process(Item *p,U16 n){typedef int Local; struct S {Local m;}; struct S s={.m=2};return s.m+p->x+n;}'),
          'pointer_alias':(common+'typedef unsigned char *Bytes;\n','int process(Bytes p,U16 n){if(p != ((void*)0)) return p[0]+n+1;return 0;}',common+'typedef unsigned char *Bytes;\n','int process(Bytes p,U16 n){if(p) return p[0]+n+2;return 0;}'),
          'stdlib':('#include <stdio.h>\n#include <time.h>\n','long process(FILE *p,int n){return ftell(p)+clock()+n+1;}','#include <stdio.h>\n#include <time.h>\n','long process(FILE *p,int n){return ftell(p)+clock()+n+2;}'),
          'live_line':(common,'int process(Item *p,U16 n){return helper(__LINE__)+p->x+n+1;}',common,'int process(Item *p,U16 n){return helper(__LINE__)+p->x+n+2;}'),
          'implicit':('','int process(const char *p){return strlen(p)+1;}','','int process(const char *p){return strlen(p)+2;}'),
          'do_loop':(common,'int process(int n){do {if(!n)return -1; n+=1;} while(0); return n;}',common,'int process(int n){do {if(!n)return -2; n+=1;} while(0); return n;}'),
          'live_file':('extern int logpath(const char *);\n','int process(int n){return logpath(__FILE__)+n+1;}','extern int logpath(const char *);\n','int process(int n){return logpath(__FILE__)+n+2;}'),
          'sizeof_boundary':(common,'int process(Item *p, U16 n){int buffer[2];return sizeof(buffer)+p->x+n;}',common,'int process(Item *p, U16 n){int buffer[3];return sizeof(buffer)+p->x+n;}'),
          'rename_global':(common+'static int olddata=3;\n','int process(Item *p,U16 n){return p->x+olddata+n;}',common+'static int newdata=3;\n','int process(Item *p,U16 n){return p->x+newdata+n+1;}'),
          'switch_scope':('extern int helper(int);\n','int process(int n){switch(n){case 0: return helper(n); case 1: {int x=n+1;return helper(x);} case 2:{int x=n+2;return helper(x);} default:return n;}}','extern int helper(int);\n','int process(int n){switch(n){case 0: return helper(n+3); case 1: {int x=n+1;return helper(x);} case 2:{int x=n+2;return helper(x);} default:return n;}}'),
          'callback_typedef':('struct Item {int x;}; typedef struct Item Item; typedef int (*Callback)(Item *, int);\n','int process(Item *p,Callback cb){return cb(p,1);}','struct Item {int x;}; typedef struct Item Item; typedef int (*Callback)(Item *, int);\n','int process(Item *p,Callback cb){return cb(p,2);}'),
          'record_pointer_alias':('struct Item {int x;}; typedef struct Item *Ptr;\n','int process(Ptr p){return p->x+1;}','struct Item {int x;}; typedef struct Item *Ptr;\n','int process(Ptr p){return p->x+2;}'),
          'array_typedef':('typedef int A[3]; extern int f(int *);\n','int process(int n){A arr={n,1,2};return f(arr);}','typedef int A[3]; extern int f(int *);\n','int process(int n){A arr={n,1,3};return f(arr);}'),
          'external_layout':('struct Parser {long x; int data;};struct Client {struct Parser p; int status;};\n','int process(struct Client *c){return c->p.data+c->status+1;}','struct Parser {long x; long pad[8]; int data;};struct Client {struct Parser p; int status;};\n','int process(struct Client *c){return c->p.data+c->status+2;}'),
          'unrelated_function':('extern int unrelated1(int); extern int wanted(int); int prior(int x){return unrelated1(x); }\n','int process(int n){return wanted(n)+1;}','extern int unrelated2(int); extern int wanted(int); int prior(int x){return unrelated2(x)+unrelated2(x+2); }\n','int process(int n){return wanted(n)+1;}'),
          'external_data':('static volatile int d=3;\n','int process(int n){return d+n+1;}','static volatile int d=4;\n','int process(int n){return d+n+2;}'),
          'pointer_type_change':('','int process(const unsigned char *p){return p[0]+1;}','','int process(const void *src){const unsigned char *p=(const unsigned char *)src;return p[0]+2;}'),
          'layout_tail_irrelevant':('struct Item {int x;};\n','int process(struct Item *p){return p->x+1;}','struct Item {int x;int y;};\n','int process(struct Item *p){return p->x+2;}'),
          'unsigned_range':('extern int helper(int);\n','int process(unsigned long n){if(n>18446744073709551615UL)return helper(1); return n+1;}','extern int helper(int);\n','int process(unsigned long n){if(n>18446744073709551615UL)return helper(1); return n+2;}'),
        }
        if a.only:
            if not set(a.only)<=set(fixtures):raise ValueError('unknown fixture names: '+str(set(a.only)-set(fixtures)))
            fixtures={k:v for k,v in fixtures.items() if k in a.only}
        for pid,(ha,sa,hb,sb) in fixtures.items():
            for opt in ('O0','O2'):
                r={'project':'fixture','patch_id':pid,'sample_id':pid+'_'+opt,'function_name':'process','optimization':opt,'metadata':{}}
                for side,header,src in [('before',ha,sa),('after',hb,sb)]:
                    b=d/(pid+'_'+side+'_'+opt);b.mkdir();(b/'generated.h').write_text(header);f=b/'a.c';f.write_text('#include "generated.h"\n'+src+'\n');ir=b/'unit.ll';saved=art/(r['sample_id']+side+'.ll');obj=art/(r['sample_id']+side+'.o');argv=[str(wrapper),'-std=gnu89' if pid=='implicit' else '-std=gnu11','-g','-'+opt,'-fPIC','-x','c','-S','-emit-llvm',str(f),'-o',str(ir)];subprocess.run(argv,cwd=b,check=True);shutil.copy2(ir,saved);subprocess.run([clang,'-c','-x','ir',str(saved),'-o',str(obj)],check=True)
                    r['metadata'][side+'_compile']={'frontend':argv,'cwd':str(b)};r['metadata']['module_ir_'+side]=str(saved);r['metadata']['object_'+side]=str(obj);r['source_'+side]=src;r['llvm_ir_'+side]=saved.read_text();r['assembly_'+side]=subprocess.check_output([a.objdump,'-dr','--no-show-raw-insn','--disassemble-symbols=process',str(obj)],text=True);shutil.rmtree(b)
                rows.append(r)
        (raw/'train.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows));run(cap,'audit','--inputs',raw,'--store',store,'--deep')
        args=['stats','--inputs',raw,'--context-store',store,'--cache',d/'stats.sqlite','--clang',clang,'--objdump',a.objdump,'--jobs',str(a.jobs),'--allow-stdlib','--verify-ir']
        if a.clang_format:args+=['--clang-format',a.clang_format]
        if a.libclang:args+=['--libclang',a.libclang]
        run(norm,*args);run(norm,'export','--cache',d/'stats.sqlite','--out',d/'out','--require-units','--require-consistent')
        db=sqlite3.connect(d/'stats.sqlite');got={i:json.loads(v) for i,v in db.execute('select sample_id,payload from result')};db.close()
        for k,v in got.items():print(k,('OK' if v['ok'] else str(v)),flush=True)
        if not a.only:
            for opt in ('O0','O2'):
                r=got['rename_'+opt];assert r['ok'],r
                assert 'unsigned short' in r['source_canonical_diff'] and 'unsigned long' in r['source_canonical_diff']
                assert 'if (0)' not in r['source_canonical_diff'] and str(d) not in r['source_canonical_diff']
                matches=r['identifier_mapping']['local_matches'];assert any(x['before']=='n' and x['after']=='count' for x in matches),matches;assert any(x['before']=='len' and x['after']=='length' for x in matches),matches
                assert r['normalization_quality']['canonical_validation']['before']=='whole_module_ir_equal'
                assert r['binary_symbol_mapping']['symbols'].get('helper') in r['source_canonical_diff']
                assert 'helper' not in r['assembly_normalized_before']
                assert got['sizeof_boundary_'+opt]['ok'],got['sizeof_boundary_'+opt]
                assert 'sizeofbuffer' not in got['sizeof_boundary_'+opt]['source_canonical_diff']
                for name in ('implicit','do_loop','live_file'):assert got[name+'_'+opt]['ok'],got[name+'_'+opt]
                assert 'live_environment_path' in got['live_file_'+opt]['normalization_quality']['flags']
                assert 'strlen' in got['implicit_'+opt]['source_canonical_diff']
                for name in ('designated','localtype','insertarg','rename_global','pointer_alias','stdlib','live_line'):assert got[name+'_'+opt]['ok'],got[name+'_'+opt]
                assert got['pointer_alias_'+opt]['normalization_quality']['counts'].get('pointer_typedef_expanded',0)>=2,got['pointer_alias_'+opt]
                assert 'ftell' in got['stdlib_'+opt]['source_canonical_diff'] and 'clock' in got['stdlib_'+opt]['source_canonical_diff'],got['stdlib_'+opt]['source_canonical_diff']
                assert 'environment_macro_reachable_unresolved' in got['live_line_'+opt]['normalization_quality']['flags']
                assert 'source_filename' not in r['llvm_ir_normalized_before'] and '!dbg' not in r['llvm_ir_normalized_before']
                assert r['normalization_quality']['before']['removed_environment_paths']>=1
                assert got['localtype_'+opt]['normalization_quality']['binary_observability']=='instruction_or_relocation_difference'
                assert not got['typedef_only_'+opt]['ok'] and got['typedef_only_'+opt]['reason'] in ('empty_after_canonicalization','context_only_change'),got['typedef_only_'+opt]
        for opt in ('O0','O2'):
            def get(name):return got.get(name+'_'+opt)
            for name in ('switch_scope','callback_typedef','record_pointer_alias','array_typedef','external_layout','external_data','unsigned_range'):
                r=get(name)
                if r is not None:assert r['ok'],(name,r)
            if (r:=get('switch_scope')):
                assert r['normalization_quality']['local_alignment_audit']['aligned_declaration_identity_conflicts']==0,r
                assert r['normalization_quality']['canonical_changed_lines']==2,r['source_canonical_diff']
                ms=r['identifier_mapping']['local_matches'];assert len([m for m in ms if m['before']==m['after']=='x'])==2,ms
            if (r:=get('callback_typedef')):
                assert r['normalization_quality']['counts'].get('complex_declarator_expanded',0)>=2,r
                assert __import__('re').search(r'\(\s*\*\s*arg1\s*\)\s*\(',r['source_canonical_before']),r['source_canonical_before']
            if (r:=get('record_pointer_alias')):assert r['normalization_quality']['counts'].get('complex_declarator_expanded',0)>=2,r
            if (r:=get('array_typedef')):assert r['normalization_quality']['counts'].get('complex_declarator_expanded',0)>=2,r
            if (r:=get('pointer_type_change')):
                assert r['ok'],r;assert 'arg0' in r['source_canonical_after'] and 'arg1' not in r['source_canonical_after'],r['source_canonical_after']
            if (r:=get('layout_tail_irrelevant')):
                assert r['ok'],r;assert 'external_record_layout_change' not in r['normalization_quality']['flags'],r['normalization_quality']['layout_analysis']
            if (r:=get('external_layout')):assert 'external_record_layout_change' in r['normalization_quality']['flags'],r
            if (r:=get('external_data')):assert 'external_data_initializer_change' in r['normalization_quality']['flags'],r
            if (r:=get('unrelated_function')):assert not r['ok'] and r['reason']=='empty_after_canonicalization',r
            for r in got.values():
                if r['ok']:
                    q=r['normalization_quality'];assert all(q['binary_validation'][s]['instruction_bytes_verified'] and q['binary_validation'][s]['negative_relative_relocation']==0 for s in ('before','after'))
                    assert 'assembly_normalized_diff' not in r and all('reloc +-' not in r['assembly_normalized_'+s] for s in ('before','after'))
        print(f'PASS: {len(rows)} real compiled fixture variants; selected fixture assertions and binary boundary checks.')
    finally:
        if not a.keep_fixture:shutil.rmtree(d)
        else:print('Fixture retained:',d)
if __name__=='__main__':main()
