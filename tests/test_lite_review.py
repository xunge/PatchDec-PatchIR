"""Independent regression probes for projection boundaries and exact diff claims."""
from collections import Counter
from itertools import product
import re

import pytest

from patchir.lite import project_lite, project_pair
from patchir.minimal_diff import edit_distance, minimal_diff


def _distance(a, b):
    # Independent insert/delete DP oracle, deliberately not the LCS implementation.
    dp = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        new = [i]
        for j, y in enumerate(b, 1):
            new.append(dp[j-1] if x == y else min(dp[j], new[-1]) + 1)
        dp = new
    return dp[-1]


def test_shortest_diff_exhaustive_repetitions():
    texts = [''.join(xs) for n in range(4) for xs in product(('a\n', 'b\n'), repeat=n)]
    for before, after in product(texts, repeat=2):
        patch = minimal_diff(before, after)
        lines = patch.splitlines(keepends=True)
        assert ''.join(s[1:] for s in lines if s[0] != '+') == before
        assert ''.join(s[1:] for s in lines if s[0] != '-') == after
        expected = _distance(before.splitlines(), after.splitlines())
        assert sum(s[0] in '+-' for s in lines) == expected
        assert edit_distance(before, after) == expected


def test_per_block_instruction_ssa_cfg_phi_multiplicities_preserved():
    before = '''define internal fastcc i32 @func0(ptr nonnull %a0, i32 %a1) unnamed_addr {
r0:
  switch i32 %a1, label %r1 [
    i32 0, label %r1
    i32 1, label %r2
  ]
r1:
  %v1_0 = phi i32 [ 0, %r0 ], [ 0, %r0 ]
  %v1_1 = load volatile i32, ptr %a0, align 4
  br label %r2
r2:
  %v2_0 = phi i32 [ %v1_0, %r1 ], [ 1, %r0 ]
  %v2_1 = call fastcc i32 @func1(ptr nonnull dereferenceable(64) %a0)
  %v2_2 = add nsw i32 %v2_0, %v2_1
  ret i32 %v2_2
}
'''
    after, report = project_lite(before)
    assert report['success']
    # Independent per-block instruction lines: only call attributes may differ.
    def blocks(text):
        result, current = {}, None
        for line in text.splitlines():
            if re.fullmatch(r'[-\w.]+:', line):
                current = line[:-1]; result[current] = []
            elif current is not None and line != '}':
                result[current].append(line)
        return result
    full_blocks, lite_blocks = blocks(before), blocks(after)
    assert full_blocks.keys() == lite_blocks.keys()
    for block in full_blocks:
        assert len(full_blocks[block]) == len(lite_blocks[block])
        for original, projected in zip(full_blocks[block], lite_blocks[block]):
            assert Counter(re.findall(r'%[-\w.]+', original)) == Counter(re.findall(r'%[-\w.]+', projected))
            assert Counter(re.findall(r'label %[-\w.]+', original)) == Counter(re.findall(r'label %[-\w.]+', projected))
            if ' call ' not in original:
                assert projected == original
    assert after.count('[ 0, %r0 ]') == 2
    assert 'fastcc' in after and 'volatile' in after and 'nsw' in after


def test_reject_unbalanced_vector_parameter_type():
    original = 'define void @func0(<4 x i32 %a0) {\nr0:\n  ret void\n}\n'
    projected, report = project_lite(original)
    assert not report['success'] and projected == original


def test_reject_unknown_body_instruction():
    original = 'define void @func0() {\nr0:\n  this_is_not_an_instruction readonly\n}\n'
    projected, report = project_lite(original)
    assert not report['success'] and projected == original


def test_reject_unknown_top_level_text():
    original = 'define void @func0() {\nr0:\n  ret void\n}\nthis is junk\n'
    projected, report = project_lite(original)
    assert not report['success'] and projected == original


def test_nonterminated_changed_line_pair_fails_explicitly():
    # The full-context wire protocol cannot separate two unterminated changed
    # lines. This is correctly gated as failure rather than accepted corruption.
    pair = project_pair('define void @f() { ret void }', 'define void @g() { ret void }')
    assert not pair['projection_quality']['success']


def test_unknown_attribute_payload_is_preserved():
    original='define internal i32 @f(ptr unknown(nonnull) %a0) unknown(readonly) {\nr0:\n  %v0 = call i32 %a0(ptr unknown(nonnull) %a0) unknown(readonly)\n  ret i32 %v0\n}\n'
    lite,report=project_lite(original)
    assert report['success']
    assert lite==original.replace('define internal ','define ')
