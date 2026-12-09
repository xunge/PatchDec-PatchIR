import json
from pathlib import Path
import pytest
from patchir.lite import project_lite as v1
from patchir.lite_v2 import project_v2, project_pair_v2, RULES, validate_graph

IR='''define internal i32 @f(ptr %a0, i32 %a1) {
r0:
  call void @llvm.lifetime.start.p0(i64 4, ptr %a0)
  %v0 = add nuw nsw i32 %a1, 1
  %v1 = freeze i32 %v0
  call void @llvm.memset.p0.i64(ptr align 8 %a0, i8 0, i64 4, i1 true)
  store atomic volatile i32 %v1, ptr %a0 release, align 4
  call void @llvm.lifetime.end.p0(i64 4, ptr %a0)
  ret i32 %v1
}
'''


def test_none_and_v1_are_frozen():
    assert project_v2(IR,[])[0]==IR
    assert project_v2(IR,['strip-inferred-attributes'])[0]==v1(IR)[0]
    from patchdec_pipeline.common import file_sha
    frozen=json.loads(Path('tests/fixtures/lite_v2/frozen.json').read_text())
    for path,h in frozen['code'].items():assert file_sha(path)==h


def test_independent_rules_and_preserved_flags():
    life,q=project_v2(IR,['strip-lifetime-intrinsics'])
    assert q['success'] and 'llvm.lifetime' not in life and 'nuw nsw' in life
    arith,q=project_v2(IR,['abstract-arithmetic-flags'])
    assert q['success'] and 'nuw' not in arith and 'nsw' not in arith and 'lifetime' in arith
    assert 'freeze' in arith and 'atomic volatile' in arith
    mem,q=project_v2(IR,['normalize-memory-intrinsics'])
    assert q['success'] and 'memset(ptr align 8 %a0, i8 0, i64 4, i1 true)' in mem
    assert 'store atomic volatile' in mem and 'lifetime' in mem
    assert project_v2(mem,['normalize-memory-intrinsics'])[0]==mem


def test_abi_unknown_and_used_lifetime_untouched():
    text=IR.replace('i32 @f','fastcc signext i32 @f').replace('ptr %a0, i32','ptr sret(i32) align 8 %a0, i32')
    text=text.replace('call void @llvm.lifetime.start.p0','%unused = call void @llvm.lifetime.start.p0')
    text=text.replace('  ret i32 %v1','  call void @llvm.memcpy.inline.p0.p0.i64(ptr %a0, ptr %a0, i64 4, i1 false)\n  ret i32 %v1')
    out,q=project_v2(text,RULES)
    assert q['success'] and '%unused = call void @llvm.lifetime.start.p0' in out
    assert 'memcpy.inline' in out and 'sret(i32) align 8' in out and 'fastcc signext' in out
    assert q['skipped']


def test_empty_auxiliary_patch_and_graph_validation():
    after=IR.replace('  call void @llvm.lifetime.start.p0(i64 4, ptr %a0)\n','')
    pair=project_pair_v2(IR,after,['strip-lifetime-intrinsics'])
    assert pair['projection_quality']['success'] and pair['empty_lite_diff']
    assert not validate_graph(IR)['issues']
    assert validate_graph(IR.replace('ret i32 %v1','ret i32 %missing'))['issues']
    phi='define i32 @f(i1 %a) {\nr0:\n  br i1 %a, label %r1, label %r1\nr1:\n  %v = phi i32 [ 0, %r0 ], [ 0, %r0 ]\n  ret i32 %v\n}\n'
    assert not validate_graph(phi)['issues']
    assert validate_graph(phi.replace(', [ 0, %r0 ]',''))['issues']


def test_unknown_rules_fail():
    with pytest.raises(ValueError):project_v2(IR,['surprise'])


def test_all_rules_idempotent_and_auxiliary_result_not_deleted():
    a,q=project_v2(IR,RULES)
    b,r=project_v2(a,RULES)
    assert q['success'] and r['success'] and a==b
    assert q['checks']['allowed_instruction_deletions']


def test_named_type_is_not_ssa_but_value_with_same_name_is_checked():
    text='%S = type { i32 }\ndefine i32 @f(ptr %p) {\nr0:\n  %v = load %S, ptr %p\n  %x = extractvalue %S %v, 0\n  ret i32 %x\n}\n'
    assert not validate_graph(text)['issues']
    assert project_v2(text,[])[0]==text and project_v2(text,[])[1]['success']
    bad=text.replace('ret i32 %x','ret i32 %S')
    assert validate_graph(bad)['issues']


def test_undefined_ssa_at_line_end_is_not_a_type():
    text='define i32 @f(i32 %a) {\nr0:\n  %v = add i32 %a, %missing\n  %x = add i32 %v, 1\n  ret i32 %x\n}\n'
    assert validate_graph(text)['issues']


def test_rewrite_cannot_change_live_ssa_use_to_another_defined_value():
    class WrongContext:
        def rewrite(self,line):return '  %v = addr.calc(ptr %a1, index_bits=64, offset=1)\n',None
    text='define ptr @f(ptr %a0, ptr %a1) {\nr0:\n  %v = getelementptr i8, ptr %a0, i64 1\n  ret ptr %v\n}\n'
    out,q=project_v2(text,['normalize-address-expressions'],WrongContext())
    assert out==text and not q['success']


def test_per_instruction_ssa_dependencies_cannot_be_swapped():
    class Swap:
        def rewrite(self,line):
            return (line.replace('getelementptr i8, ptr %a0, i64 1','addr.calc(ptr %a1, index_bits=64, offset=1)').replace('getelementptr i8, ptr %a1, i64 1','addr.calc(ptr %a0, index_bits=64, offset=1)'),None)
    text='define ptr @f(ptr %a0, ptr %a1) {\nr0:\n  %v0 = getelementptr i8, ptr %a0, i64 1\n  %v1 = getelementptr i8, ptr %a1, i64 1\n  ret ptr %v0\n}\n'
    out,q=project_v2(text,['normalize-address-expressions'],Swap())
    assert not q['success'] and out==text


def test_symbolic_offset_multiply_is_a_value_reference_not_pointer_type():
    text='define ptr @f(ptr %a, i64 %i) {\nr0:\n  %v = addr.calc(ptr %a, index_bits=64, offset=0, terms=[i64 %i * 8])\n  ret ptr %v\n}\n'
    graph=validate_graph(text)
    assert not graph['issues']
    assert graph['structure']['functions'][0]['blocks'][0]['ssa_references']['%i']==1


def test_memcpy_memmove_and_atomic_intrinsic_are_distinct():
    text='''define void @f(ptr %a, ptr %b, i64 %n) {
r0:
  call void @llvm.memcpy.p0.p0.i64(ptr align 4 %a, ptr %b, i64 %n, i1 true)
  call void @llvm.memmove.p0.p0.i64(ptr %a, ptr %b, i64 %n, i1 false)
  call void @llvm.memcpy.element.unordered.atomic.p0.p0.i64(ptr %a, ptr %b, i64 %n, i32 4)
  ret void
}
'''
    out,q=project_v2(text,['normalize-memory-intrinsics'])
    assert q['success']
    assert 'memcpy(ptr align 4 %a, ptr %b, i64 %n, i1 true)' in out
    assert 'memmove(ptr %a, ptr %b, i64 %n, i1 false)' in out
    assert 'call void @llvm.memcpy.element.unordered.atomic.p0.p0.i64' in out


def test_each_rule_rejects_unbalanced_input_without_relying_on_v1_rule():
    text='define i32 @f(<4 x i32 %a) {\nr0:\n  %v = add nuw i32 1, 2\n  ret i32 %v\n}\n'
    out,q=project_v2(text,['abstract-arithmetic-flags'])
    assert not q['success'] and out==text


def test_lifetime_with_abi_or_unknown_argument_attributes_stays_raw():
    for attribute in ('byval(i32)','sret(i32)','unknown_attr'):
        text='define void @f(ptr %a) {\nr0:\n  call void @llvm.lifetime.start.p0(i64 4, ptr '+attribute+' %a)\n  ret void\n}\n'
        out,q=project_v2(text,['strip-lifetime-intrinsics'])
        assert q['success'] and out==text and q['skipped']
