from pathlib import Path
import pytest
from patchdec_pipeline.common import file_sha
from patchir.compact_address import CompactAddressContext, build_helper

@pytest.fixture(scope='module')
def helper(tmp_path_factory):
    return build_helper(tmp_path_factory.mktemp('compact')/'oracle')

def context(tmp_path,helper,layout='e-p:64:64-p3:64:64:64:32-i64:64'):
    p=tmp_path/'module.ll';p.write_text('target datalayout = "'+layout+'"\ndefine void @f() { ret void }\n')
    return CompactAddressContext(p,file_sha(p),helper)

@pytest.mark.parametrize('body,expected',[
 ('i8, ptr %a, i64 %i','addr.inbounds(%a, %i)'),
 ('[64 x i8], ptr %a, i64 0, i64 %i','addr.inbounds(%a, %i)'),
 ('[2 x [3 x i32]], ptr %a, i64 0, i64 0, i64 %i','addr.inbounds(%a, %i * 4)'),
 ('{ i8, i64 }, ptr %a, i64 0, i32 1','addr.inbounds(%a, 8)'),
])
def test_safe_native_inbounds_paths(tmp_path,helper,body,expected):
    c=context(tmp_path,helper);out,reason=c.rewrite('%v = getelementptr inbounds '+body+'\n')
    assert reason is None and out=='%v = '+expected+'\n'
    assert c.proofs[-1]['result']['layout']

def test_embedded_constant_and_noninbounds_scaled_offset(tmp_path,helper):
    c=context(tmp_path,helper)
    out,reason=c.rewrite('%v = load ptr, ptr getelementptr inbounds ({ptr, ptr}, ptr @g, i64 0, i32 1)\n')
    assert out=='%v = load ptr, addr.inbounds(@g, 8)\n' and reason is None
    out,reason=c.rewrite('%v = getelementptr { [4 x i32], i8 }, ptr %a, i64 0, i32 0, i64 %i\n')
    assert out=='%v = addr(%a, %i * 4)\n' and reason is None
    out,reason=c.rewrite('%v = getelementptr [4 x i32], ptr %a, i64 %i, i64 2\n')
    assert out=='%v = addr(%a, %i * 16 + 8)\n' and reason is None

@pytest.mark.parametrize('body',[
 'i8, ptr addrspace(3) %a, i64 %i',
 'i8, ptr %a, i32 %i',
])
def test_explicit_semantics_retained(tmp_path,helper,body):
    c=context(tmp_path,helper);out,reason=c.rewrite('%v = getelementptr '+body+'\n')
    assert reason is None and 'addr.calc(' in out
    if 'addrspace' in body:assert 'addrspace(3)' in out and 'index_bits=32' in out
    else:assert 'i32 %i * 1' in out

def test_unsafe_inbounds_and_non64_default(tmp_path,helper):
    c=context(tmp_path,helper)
    line='%v = getelementptr inbounds [2 x i8], ptr %a, i64 4611686018427387904, i64 -9223372036854775808\n'
    assert c.rewrite(line)[0]==line
    c=context(tmp_path,helper,'e-p:32:32-i64:64')
    out,reason=c.rewrite('%v = getelementptr i8, ptr %a, i32 %i\n')
    assert reason is None and 'index_bits=32' in out and 'addr.calc(' in out


def test_negative_constant_and_nondefault_inbounds(tmp_path,helper):
    c=context(tmp_path,helper)
    out,reason=c.rewrite('%v = getelementptr inbounds i32, ptr %a, i64 -2\n')
    assert reason is None and out=='%v = addr.inbounds(%a, -8)\n'
    out,reason=c.rewrite('%v = getelementptr inbounds [64 x i8], ptr addrspace(3) %a, i32 0, i32 %i\n')
    assert reason is None and 'addr.calc.inbounds(ptr addrspace(3) %a, index_bits=32' in out
    original='%v = getelementptr inbounds i32, ptr %a, i64 4611686018427387904\n'
    assert c.rewrite(original)[0]==original


def test_multiple_indices_and_constraints_not_collapsed(tmp_path,helper):
    c=context(tmp_path,helper)
    line='%v = getelementptr inbounds [4 x i32], ptr %a, i64 %i, i64 2\n'
    assert c.rewrite(line)[0]==line
    line='%v = getelementptr inbounds i8, ptr addrspace(3) %a, i64 %i\n'
    assert c.rewrite(line)[0]==line  # truncation poison must not disappear
    out,reason=c.rewrite('%v = getelementptr [3 x i32], ptr %a, i64 %i, i64 %j\n')
    assert reason is None and out=='%v = addr(%a, %i * 12 + %j * 4)\n'


def test_projection_retains_scaled_ssa_and_individual_geps(tmp_path,helper):
    from patchir.lite_v2 import project_v2,validate_graph
    c=context(tmp_path,helper)
    text='define ptr @f(ptr %a, i64 %i) {\nr0:\n  %v0 = getelementptr inbounds i32, ptr %a, i64 %i\n  %v1 = getelementptr inbounds i8, ptr %v0, i64 8\n  ret ptr %v1\n}\n'
    out,q=project_v2(text,['normalize-address-expressions'],c)
    assert q['success'] and '%v0 = addr.inbounds(%a, %i * 4)' in out and '%v1 = addr.inbounds(%v0, 8)' in out
    assert validate_graph(out)['instruction_ssa_uses']==validate_graph(text)['instruction_ssa_uses']
