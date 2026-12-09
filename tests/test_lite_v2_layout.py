from pathlib import Path
import subprocess
import pytest
from patchir.lite_v2_address import AddressContext, build_helper
from patchdec_pipeline.common import file_sha


@pytest.fixture(scope='module')
def helper(tmp_path_factory):
    return build_helper(tmp_path_factory.mktemp('layout')/'layout')


def ctx(tmp_path,helper,layout='e-p:64:64-p3:64:64:64:32-i64:64'):
    module=tmp_path/'original.ll'
    module.write_text('target datalayout = "'+layout+'"\n%S = type { i8, i64 }\ndefine void @f() { ret void }\n')
    return AddressContext(module,file_sha(module),helper)


def test_real_layout_padded_struct_dynamic_array_and_constant_expression(tmp_path,helper):
    c=ctx(tmp_path,helper)
    text='  %v = getelementptr inbounds { i8, i64 }, ptr %a, i64 0, i32 1\n'
    out,reason=c.rewrite(text)
    assert reason is None and 'offset=8' in out and '%v = addr.calc.inbounds(ptr %a' in out
    out,reason=c.rewrite('  %v = getelementptr [3 x i64], ptr %a, i64 %i, i64 %j\n')
    assert reason is None and 'i64 %i * 24' in out and 'i64 %j * 8' in out
    out,reason=c.rewrite('  %v = load ptr, ptr getelementptr inbounds ({ptr, ptr, ptr}, ptr @g, i64 0, i32 2)\n')
    assert reason is None and 'load ptr, ptr addr.calc.inbounds(ptr @g, index_bits=64, offset=16)' in out


def test_index_width_address_space_and_missing_hash(tmp_path,helper):
    c=ctx(tmp_path,helper)
    out,reason=c.rewrite('  %v = getelementptr i16, ptr addrspace(3) %a, i64 %i\n')
    assert reason is None and 'index_bits=32' in out and 'ptr addrspace(3) %a' in out and 'i64 %i * 2' in out
    original='  %v = getelementptr %type.unknown, ptr %a, i64 0, i32 1\n'
    out,reason=c.rewrite(original)
    assert out==original and reason
    with pytest.raises(ValueError,match='hash'):AddressContext(c.module,'0'*64,helper)
    c.module.write_text(c.module.read_text()+'; changed\n')
    with pytest.raises(ValueError,match='hash'):c.rewrite('  %v = getelementptr i8, ptr %a, i64 %i\n')


def test_inbounds_cancelling_overflow_is_not_collapsed(tmp_path,helper):
    c=ctx(tmp_path,helper)
    original='  %v = getelementptr inbounds [2 x i8], ptr %a, i64 4611686018427387904, i64 -9223372036854775808\n'
    out,reason=c.rewrite(original)
    assert out==original and 'inbounds' in reason


def test_struct_offset_larger_than_pointer_index_width_stays_raw(tmp_path,helper):
    c=ctx(tmp_path,helper)
    original='  %v = getelementptr inbounds { [4294967296 x i8], i8 }, ptr addrspace(3) %a, i32 0, i32 1\n'
    out,reason=c.rewrite(original)
    assert out==original and reason
