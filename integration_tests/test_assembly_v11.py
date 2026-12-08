import importlib.util, pathlib, shutil, subprocess, sys
import pytest
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

def api():
    assert importlib.util.find_spec('patchdec_assembly') is not None, 'unified assembly package missing'
    import patchdec_assembly
    return patchdec_assembly

@pytest.mark.parametrize('opt',range(4))
def test_real_elf_constants_calls_and_validated_pair(tmp_path,opt):
    a=api()
    if not shutil.which('clang-18'):pytest.skip('Clang 18 unavailable')
    src=tmp_path/'a.c';obj=tmp_path/'a.o'
    src.write_text('extern int puts(const char*); extern double g(double); double target(double x) { __asm__("nop"); puts("Hello"); if(x>0) return g(x)+__builtin_nan(""); return x+3.25; }')
    subprocess.run(['clang-18',f'-O{opt}','-c',str(src),'-o',str(obj)],check=True)
    side=a.extract_function(obj,'target'); raw,norm,q=a.render_pair(side,{'target':'func0','g':'func1','puts':'puts'})
    assert 'target:' in raw and 'func0:' in norm
    assert 'nop' in raw and '%rip' not in raw
    assert 'data_bytes: ' in raw and '48656c6c6f00' in raw
    assert 'call g' in raw or 'jmp g' in raw
    assert q['reversible_symbol_mapping'] and q['instruction_bytes_identical']
    assert [l for l in raw.splitlines() if 'data_' in l]==[l for l in norm.splitlines() if 'data_' in l]

def compile_side(tmp_path,text,opt=2,**kwargs):
    a=api();src=tmp_path/(str(len(list(tmp_path.iterdir())))+'.c');obj=src.with_suffix('.o');src.write_text(text)
    subprocess.run(['clang-18',f'-O{opt}','-c',str(src),'-o',str(obj)],check=True)
    return a.extract_function(obj,'target',**kwargs)

def test_data_only_change_is_visible(tmp_path):
    import function_only as fo
    x=compile_side(tmp_path,'double target(double x){return x+3.25;}')
    z=compile_side(tmp_path,'double target(double x){return x+7.25;}')
    assert [i['bytes'] for i in x.ins]==[i['bytes'] for i in z.ins]
    assert fo.observability(x,z)[0]=='instruction_or_relocation_difference'
    assert fo.observability(x,z)[1]['data_content_changed']

def test_mutable_and_initializer_placeholders_are_not_constants(tmp_path):
    a=api();side=compile_side(tmp_path,'extern int external; int variable=7; static int * const p=&external; int target(void){return variable+*p;}')
    raw,_,q=a.render_pair(side,{'target':'func0'})
    assert 'data_bytes:' not in raw
    assert any(x['reason']=='mutable_data' for x in q['data_reference_failures'])

def test_tail_indirect_labels_nops_and_none_mode(tmp_path):
    a=api();side=compile_side(tmp_path,'extern int g(int); int target(int x,int(*p)(int)){__asm__("nop"); while(x>4){x=p(x);} if(x==0)return g(x); return x;}',opt=1,assembly_data_mode='none')
    raw,norm,q=a.render_pair(side,{'target':'func0','g':'func1'})
    assert 'jmp g' in raw
    assert 'call r' in raw
    assert 'L0:' in raw and 'nop' in raw
    assert 'data_bytes:' not in raw
    assert q['local_targets_valid']

def test_read_width_and_nonzero_section_addend(tmp_path):
    a=api();side=compile_side(tmp_path,'static const double vals[]={2.5,3.5,4.5}; double target(int x){return vals[x?1:2];}',opt=0)
    raw,_,q=a.render_pair(side,{'target':'func0'})
    assert 'data_bytes:' in raw
    # The address-only reference is bounded by the true ELF object size.
    for r in side.assembly_model['records']:
        for d in r['data']:assert d['size']<=24

def test_addressed_keeps_relocations_and_bytes_stay_identical(tmp_path):
    a=api();side=compile_side(tmp_path,'extern int g(int); int target(int x){return g(x);}',assembly_format='addressed')
    raw,norm,q=a.render_pair(side,{'target':'func0','g':'func1'})
    assert 'reloc +' in raw and 'R_X86_64_PLT32' in raw
    assert q['reversible'] and q['instruction_bytes_equal']

def test_bounded_subprocess_output(tmp_path):
    a=api()
    import binary32
    with pytest.raises(ValueError,match='output too large'):
        binary32.run([sys.executable,'-c','print("x"*10000)'],{'timeout':5,'max_bytes':100})

def test_simd_and_nonzero_constant_addend(tmp_path):
    a=api();asm=tmp_path/'case.s';obj=tmp_path/'case.o'
    asm.write_text('.text\n.globl target\n.type target,@function\ntarget:\n movups pool+16(%rip), %xmm0\n ret\n.size target, .-target\n.section .rodata\n.type pool,@object\npool:\n.zero 16\n.byte 1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16\n.size pool, .-pool\n')
    subprocess.run(['clang-18','-c',str(asm),'-o',str(obj)],check=True)
    side=a.extract_function(obj,'target');raw,_,_=a.render_pair(side,{'target':'func0'})
    assert '0102030405060708090a0b0c0d0e0f10' in raw
    assert '[rip + pool+0x10]' in raw

def test_initializer_relocations_are_not_runtime_values(tmp_path):
    a=api();asm=tmp_path/'case.s';obj=tmp_path/'case.o'
    asm.write_text('.text\n.globl target\n.type target,@function\ntarget:\n movq pool(%rip), %rax\n ret\n.size target, .-target\n.section .rodata\n.type pool,@object\npool:\n.quad external\n.size pool, .-pool\n')
    subprocess.run(['clang-18','-c',str(asm),'-o',str(obj)],check=True)
    side=a.extract_function(obj,'target');raw,_,q=a.render_pair(side,{'target':'func0'})
    assert 'data_bytes:' not in raw
    assert q['data_reference_failures'][0]['reason']=='unresolved_data_initializer_relocation'

def test_unrelocated_rip_function_address_is_symbol_slot(tmp_path):
    a=api();asm=tmp_path/'case.s';obj=tmp_path/'case.o'
    asm.write_text('.text\n.globl target\n.type target,@function\ntarget:\n lea helper(%rip), %rax\n ret\n.size target, .-target\n.type helper,@function\nhelper:\n ret\n.size helper, .-helper\n')
    subprocess.run(['clang-18','-c',str(asm),'-o',str(obj)],check=True)
    side=a.extract_function(obj,'target');raw,norm,q=a.render_pair(side,{'target':'func0','helper':'func1'})
    assert '[rip + helper]' in raw
    assert '[rip + func1]' in norm
    import function_only as fo
    assert 'helper' in fo.evidence(side)['refs']

def test_structural_audit_rejects_reordered_records(tmp_path):
    a=api();side=compile_side(tmp_path,'int target(int x){__asm__("nop");return x+1;}',opt=0)
    a.render_pair(side,{'target':'func0'})
    side.assembly_model['records'][0],side.assembly_model['records'][1]=side.assembly_model['records'][1],side.assembly_model['records'][0]
    with pytest.raises(ValueError,match='order'):
        a.validate_pair(side,{'target':'func0'})

def test_structural_audit_rejects_changed_constant_payload(tmp_path):
    a=api();side=compile_side(tmp_path,'double target(double x){return x+3.25;}')
    a.render_pair(side,{'target':'func0'})
    data=next(d for r in side.assembly_model['records'] for d in r['data']);data['hex']='00'*data['size']
    with pytest.raises(ValueError,match='data'):
        a.validate_pair(side,{'target':'func0'})

def test_absolute_function_address_addend_is_symbolic(tmp_path):
    a=api();asm=tmp_path/'case.s';obj=tmp_path/'case.o'
    asm.write_text('.text\n.globl target\n.type target,@function\ntarget:\n movabs $helper+1, %rax\n ret\n.size target, .-target\n.type helper,@function\nhelper:\n nop\n ret\n.size helper, .-helper\n')
    subprocess.run(['clang-18','-c',str(asm),'-o',str(obj)],check=True)
    side=a.extract_function(obj,'target');raw,norm,q=a.render_pair(side,{'target':'func0','helper':'func1'})
    assert 'movabs rax, helper+0x1' in raw
    assert 'movabs rax, func1+0x1' in norm

def test_readonly_pool_layout_drift_is_not_observable(tmp_path):
    a=api();x=compile_side(tmp_path,'double target(double x){return x+3.25;}')
    z=compile_side(tmp_path,'double unrelated(double x){return x+99.125;} double target(double x){return x+3.25;}')
    import function_only as fo
    assert a.render_pair(x,{'target':'func0'})[0]!=a.render_pair(z,{'target':'func0'})[0]
    assert fo.observability(x,z)[0]=='no_instruction_or_relocation_difference'

def test_switch_table_preserves_unresolved_symbolic_entry_metadata(tmp_path):
    a=api();asm=tmp_path/'dispatch.s';obj=tmp_path/'dispatch.o'
    asm.write_text('.text\n.globl target\n.type target,@function\ntarget:\n lea table(%rip), %rax\n movslq (%rax,%rdi,4), %rcx\n add %rax,%rcx\n jmp *%rcx\ncase0:\n mov $1,%eax\n ret\ncase1:\n mov $2,%eax\n ret\n.size target, .-target\n.section .rodata\n.type table,@object\ntable:\n.long case0-table\n.long case1-table\n.size table, .-table\n')
    subprocess.run(['clang-18','-c',str(asm),'-o',str(obj)],check=True)
    side=a.extract_function(obj,'target');raw,norm,q=a.render_pair(side,{'target':'func0'})
    assert 'jmp rcx' in raw
    assert 'data_relocation:' in raw and 'R_X86_64_PC32' in raw
    assert 'data_bytes:' not in raw
    assert not q['data_payload_complete']
    assert [l for l in raw.splitlines() if 'data_relocation:' in l]==[l for l in norm.splitlines() if 'data_relocation:' in l]

def test_real_c_switch_dispatch_keeps_all_instructions(tmp_path):
    a=api();decls=''.join(f'extern int f{i}(void);' for i in range(7));cases=''.join(f'case {i}:return f{i}();' for i in range(7))
    side=compile_side(tmp_path,decls+'int target(int x){switch(x){'+cases+'default:return -1;}}')
    raw,norm,q=a.render_pair(side,{'target':'func0',**{f'f{i}':f'func{i+1}' for i in range(7)}})
    assert q['instruction_count']==len(side.ins)
    assert 'jmp' in raw
    assert q['instruction_bytes_equal']

def test_pic_got_function_address_preserves_indirection(tmp_path):
    a=api();src=tmp_path/'pic.c';obj=tmp_path/'pic.o'
    src.write_text('int helper(int x){return x+1;} int (*target(void))(int){return helper;}')
    subprocess.run(['clang-18','-fPIC','-O2','-c',str(src),'-o',str(obj)],check=True)
    for fmt in ('compact','addressed'):
        side=a.extract_function(obj,'target',assembly_format=fmt,assembly_data_mode='none')
        raw,norm,q=a.render_pair(side,{'target':'func0','helper':'func1'})
        assert '[rip + helper-0x4]' not in raw
        assert 'GOTPCREL' in raw
        assert 'helper' in raw and 'func1' in norm
        assert 'data_bytes:' not in raw

def test_prefixed_control_relocation_keeps_prefix_and_provenance(tmp_path):
    a=api();asm=tmp_path/'prefix.s';obj=tmp_path/'prefix.o'
    asm.write_text('.text\n.globl target\n.type target,@function\ntarget:\n.byte 0xf2\ncall helper\nret\n.size target, .-target\n')
    subprocess.run(['clang-18','-c',str(asm),'-o',str(obj)],check=True)
    side=a.extract_function(obj,'target')
    # An undefined NOTYPE under an unparsed prefix is intentionally uncertain;
    # preserve the exact instruction and relocation rather than guessing identity.
    raw,norm,q=a.render_pair(side,{'target':'func0','helper':'func1'})
    assert 'repne' in raw or 'bnd' in raw
    assert 'R_X86_64_PLT32' in raw
    assert 'helper' in raw and 'func1' in norm
    assert q['instruction_bytes_equal']
