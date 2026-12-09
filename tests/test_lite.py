import itertools
from patchir.lite import project_lite, project_pair
from patchir.minimal_diff import minimal_diff, edit_distance


def test_attributes_and_protected_structure():
    full = '''define internal fastcc noundef i32 @readonly(ptr nocapture readonly align 8 %a0, ptr sret(i32) %a1) unnamed_addr noinline {
r0:
  %v0 = musttail call fastcc noundef i32 @nonnull(ptr nonnull dereferenceable(64) %a0)
  %v1 = load volatile i32, ptr %a0, align 8
  %v2 = add nuw nsw i32 %v0, 1
  ret i32 %v2
}
@str = private constant [9 x i8] c"readonly"
'''
    lite, report = project_lite(full)
    assert report['success']
    assert 'define fastcc i32 @readonly(ptr align 8 %a0, ptr sret(i32) %a1) {' in lite
    assert 'musttail call fastcc i32 @nonnull(ptr %a0)' in lite
    assert '@str = private constant [9 x i8] c"readonly"' in lite
    assert 'load volatile' in lite and 'add nuw nsw' in lite
    assert project_lite(lite)[0] == lite


def test_attribute_only_empty_and_malformed():
    a = 'define internal void @f(ptr nonnull %a) {\nr0:\n  ret void\n}\n'
    b = 'define void @f(ptr %a) {\nr0:\n  ret void\n}\n'
    pair = project_pair(a,b)
    assert pair['empty_lite_diff']
    assert pair['projection_quality']['success']
    bad = 'define internal void @f(ptr nonnull %a {\n'
    assert project_lite(bad)[0] == bad
    assert not project_lite(bad)[1]['success']


def test_exact_diff_against_dp_oracle():
    seqs = [p for n in range(5) for p in itertools.product('ab', repeat=n)]
    for a in seqs:
        for b in seqs:
            dp = list(range(len(b)+1))
            for i,x in enumerate(a):
                prev,dp = dp,[i+1]+[0]*len(b)
                for j,y in enumerate(b):
                    dp[j+1] = prev[j] if x == y else 1+min(prev[j+1],dp[j])
            x,y = ''.join(v+'\n' for v in a), ''.join(v+'\n' for v in b)
            patch = minimal_diff(x,y)
            assert edit_distance(x,y) == dp[-1]
            assert sum(l[0] in '+-' for l in patch.splitlines()) == dp[-1]
            assert ''.join(l[1:] for l in patch.splitlines(keepends=True) if l[0] != '+') == x
            assert ''.join(l[1:] for l in patch.splitlines(keepends=True) if l[0] != '-') == y


def test_multiedges_literals_abi_and_metadata_are_preserved():
    full = '''define private zeroext i32 @nonnull(ptr byval(i32) align 16 %a0, i32 signext %a1) cold custom_attr {
r0:
  %v0 = freeze i32 %a1
  %v1 = add nneg nuw nsw i32 %v0, 1
  switch i32 %v1, label %r1 [ i32 1, label %r1 i32 2, label %r1 ]
r1:
  %v2 = phi i32 [ 1, %r0 ], [ 2, %r0 ], [ 3, %r0 ]
  %v3 = load atomic volatile i32, ptr %a0 acquire, align 4
  %v4 = call ccc zeroext i32 @readonly(ptr byref(i32) align 8 nonnull %a0) custom_attr, !annotation !0
  store i32 %v3, addr.inbounds(%a0, 64)
  ret i32 %v2
}
!0 = !{!"nonnull readonly dereferenceable(64)"}
; constbytes @nonnull = 00ff726561646f6e6c79
'''
    lite,report=project_lite(full)
    assert report['success']
    assert report['removed_attributes']=={'cold':1,'nonnull':1,'private':1}
    for line in full.splitlines():
        if not (line.startswith('define') or ' = call ' in line):
            assert line in lite
    assert 'byval(i32) align 16' in lite
    assert 'byref(i32) align 8' in lite
    assert 'custom_attr' in lite


def test_multiline_signature_fails_closed():
    full='define internal void @f(\n  ptr nonnull %a0) {\nr0:\n  ret void\n}\n'
    lite,report=project_lite(full)
    assert lite == full
    assert not report['success']


def test_adjacent_attributes_at_end_of_declaration():
    lite,report=project_lite('declare void @f() readonly nofree\n')
    assert report['success']
    assert lite == 'declare void @f()\n'


def test_unrecognized_text_fails_closed():
    text='not IR\n'
    assert project_lite(text)[0] == text
    assert not project_lite(text)[1]['success']
