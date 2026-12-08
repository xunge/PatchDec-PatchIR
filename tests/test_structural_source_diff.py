import pytest
from patchdec_pipeline.source_diff import source_diff, source_diff_details


def reconstruct(patch, side):
    return ''.join(line[1:] for line in patch.splitlines(keepends=True)
                   if line[0] != ('+' if side == 'before' else '-'))


@pytest.mark.parametrize('tail', ['return 0;', 'goto done;', 'if (y) {\n        work();\n    }'])
def test_inserted_statement_keeps_previous_closing_brace(tail):
    before = 'int f() {\n    if (x) {\n        work();\n    }\n    '+tail+'\n}\n'
    inserted = '    if (z) {\n        work();\n    }\n'
    after = before.replace('    '+tail, inserted+'    '+tail)
    patch, details = source_diff_details(before, after)
    assert details['effective_mode'] == 'ast'
    assert ''.join(x[1:] for x in patch.splitlines(keepends=True) if x.startswith('+')) == inserted
    assert reconstruct(patch, 'before') == before
    assert reconstruct(patch, 'after') == after


@pytest.mark.parametrize('before,after', [('int f() { return 0;\n', 'int f() { return 1;\n'), ('x\n', 'y\n'), ('', 'abc\n'), ('é\n', 'ê\n')])
def test_fallback_and_exact_roundtrip(before, after):
    patch, details = source_diff_details(before, after)
    assert details['effective_mode'] == 'line'
    assert details['fallback_reason']
    assert reconstruct(patch, 'before') == before
    assert reconstruct(patch, 'after') == after


def test_modes_and_equal_full_context():
    assert source_diff('x\n', 'x\n', 'line') == ' x\n'
    with pytest.raises(ValueError):
        source_diff('', '', 'bogus')


@pytest.mark.parametrize('before,after', [('x', 'x\n'), ('x', 'y'), ('', 'x')])
def test_unrepresentable_unterminated_inputs_rejected(before, after):
    with pytest.raises(ValueError, match='LF-terminated'):
        source_diff(before, after)


def test_nested_change_and_repeated_returns_roundtrip():
    before = 'int f() {\n    if (x) {\n        return 0;\n    }\n    if (y) {\n        return 0;\n    }\n    return 0;\n}\n'
    after = before.replace('if (y)', 'if (z)').replace('    return 0;\n}', '    done:\n    return 1;\n}')
    patch = source_diff(before, after)
    assert reconstruct(patch, 'before') == before
    assert reconstruct(patch, 'after') == after


def test_first_inserted_block_preserves_function_closing_brace():
    before = 'int f() {\n}\n'
    inserted = 'if (x) {\nf();\n}\n'
    after = 'int f() {\n'+inserted+'}\n'
    patch = source_diff(before, after)
    assert ''.join(x[1:] for x in patch.splitlines(keepends=True) if x.startswith('+')) == inserted


@pytest.mark.parametrize('dataset,function,optimization', [('cjson_v11_preview','parse_object','O1'), ('cjson_more','print_array','O0')])
def test_cached_real_source(dataset, function, optimization):
    import json
    from pathlib import Path
    path = Path('/home/jiang/projects/patchdec/runs') / dataset / 'batch-01/normalized/train.jsonl'
    if not path.exists():
        pytest.skip('historical source cache unavailable')
    rows = [json.loads(line) for line in path.open()]
    rows = [row for row in rows if row['function_name'] == function and row['optimization'] == optimization]
    if not rows:
        pytest.skip('requested historical function unavailable')
    for row in rows:
        # Historical raw fields have no final LF and remain untouched.
        if any(row['source_'+side] and not row['source_'+side].endswith('\n') for side in ('before','after')):
            with pytest.raises(ValueError, match='LF-terminated'):
                source_diff(row['source_before'], row['source_after'])
        for prefix in ('source_normalized_', 'source_canonical_'):
            before, after = row[prefix+'before'], row[prefix+'after']
            patch, details = source_diff_details(before, after)
            assert details['effective_mode'] == 'ast', details
            assert reconstruct(patch, 'before') == before
            assert reconstruct(patch, 'after') == after
            if prefix == 'source_canonical_':
                from patchdec_pipeline.source_diff import _parse
                def nodes(root):
                    yield root
                    for child in root.named_children:
                        yield from nodes(child)
                old_nodes = list(nodes(_parse(before)))
                new_nodes = list(nodes(_parse(after)))
                old_ifs = {node.text for node in old_nodes if node.type == 'if_statement'}
                inserted = [node for node in new_nodes if node.type == 'if_statement' and node.text not in old_ifs]
                assert len(inserted) == 1
                node = inserted[0]
                source_lines = after.splitlines(keepends=True)
                inserted_lines = source_lines[node.start_point.row:node.end_point.row+1]
                assert len(inserted_lines) == 3
                assert ''.join(line for line in patch.splitlines(keepends=True) if line.startswith('+')) == ''.join('+'+line for line in inserted_lines)
                # Every complete existing if/else remains context, especially its
                # closing brace immediately before parse_object's inserted guard.
                for old in old_nodes:
                    if old.type == 'if_statement' and old.child_by_field_name('alternative') is not None:
                        block = before.splitlines(keepends=True)[old.start_point.row:old.end_point.row+1]
                        assert ''.join(' '+line for line in block) in patch


def test_structural_roundtrip_failure_falls_back(monkeypatch):
    import patchdec_pipeline.source_diff as module
    monkeypatch.setattr(module, '_structural', lambda *args: [' broken\n'])
    patch, details = module.source_diff_details('int x;\n', 'int y;\n')
    assert details['effective_mode'] == 'line'
    assert details['fallback_reason'] == 'structural diff roundtrip failed'
    assert reconstruct(patch, 'before') == 'int x;\n'
    assert reconstruct(patch, 'after') == 'int y;\n'


def test_nested_insertion_into_empty_unindented_container():
    before = 'int f() {\nif (x) {\n}\n}\n'
    inserted = 'if (z) {\nwork();\n}\n'
    after = 'int f() {\nif (x) {\n'+inserted+'}\n}\n'
    patch = source_diff(before, after)
    assert ''.join(line[1:] for line in patch.splitlines(keepends=True) if line.startswith('+')) == inserted
    assert ''.join('+'+line for line in inserted.splitlines(keepends=True)) in patch
    assert patch.endswith(' }\n }\n')
    assert reconstruct(patch, 'before') == before
    assert reconstruct(patch, 'after') == after


def test_nested_deletion_from_empty_unindented_container():
    after = 'int f() {\nif (x) {\n}\n}\n'
    removed = 'if (z) {\nwork();\n}\n'
    before = 'int f() {\nif (x) {\n'+removed+'}\n}\n'
    patch = source_diff(before, after)
    assert ''.join('-'+line for line in removed.splitlines(keepends=True)) in patch
    assert patch.endswith(' }\n }\n')
    assert reconstruct(patch, 'before') == before
    assert reconstruct(patch, 'after') == after


def test_nested_insertion_into_empty_else_body():
    before = 'int f() {\nif (x) {\n} else {\n}\n}\n'
    inserted = 'if (z) {\nwork();\n}\n'
    after = before.replace('} else {\n', '} else {\n'+inserted)
    patch = source_diff(before, after)
    assert ''.join('+'+line for line in inserted.splitlines(keepends=True)) in patch
    assert patch.endswith(' }\n }\n')


def test_actual33_minimal_candidates_and_lossless_roundtrip():
    import json
    from pathlib import Path
    path = Path('/home/jiang/projects/patchdec/dataset_cjson_examples_20261208_072647/train.jsonl')
    if not path.exists():
        pytest.skip('actual33 source fixture unavailable')
    total = 0
    for row in map(json.loads, path.read_text().splitlines()):
        before, after = row['source_normalized_before'], row['source_normalized_after']
        patch, details = source_diff_details(before, after)
        line = source_diff(before, after, mode='line')
        cost = lambda value: sum(record.startswith(('+', '-')) for record in value.splitlines())
        assert cost(patch) <= cost(line), row['sample_id']
        assert details['line_candidate_changed_lines'] == cost(line)
        assert details['selection_reason']
        assert reconstruct(patch, 'before') == before
        assert reconstruct(patch, 'after') == after
        total += cost(patch)
    assert total <= 137


def test_line_mode_bypasses_parser(monkeypatch):
    import patchdec_pipeline.source_diff as module
    def fail(*args):
        raise AssertionError('explicit line mode must not parse')
    monkeypatch.setattr(module, '_parse', fail)
    patch, details = source_diff_details('int x;\n', 'int y;\n', mode='line')
    assert details['ast_candidate_changed_lines'] is None
    assert details['selection_reason'] == 'explicit_line_mode'


def test_changed_child_ranges_preserve_unchanged_lines():
    from patchdec_pipeline.source_diff import _parse, _structural
    before = 'int f() {\n  a();\n  b();\n  c();\n}\n'
    after = 'int f() {\n  a();\n  if (x) b();\n  extra();\n  c();\n}\n'
    patch = ''.join(_structural(_parse(before), _parse(after), before.splitlines(True), after.splitlines(True), 0, 5, 0, 6))
    assert '   a();\n' in patch
    assert '   c();\n' in patch
    assert sum(line.startswith(('+', '-')) for line in patch.splitlines()) == 3


@pytest.mark.parametrize('ast_records,expected_mode,reason', [
    (['-int x;\n', '+int y;\n', ' int z;\n'], 'ast', 'ast_tie_structural_disambiguation'),
    (['-int x;\n', '-int z;\n', '+int y;\n', '+int z;\n'], 'line', 'line_fewer_changed_lines'),
])
def test_validated_candidate_cost_and_ast_tie(monkeypatch, ast_records, expected_mode, reason):
    import patchdec_pipeline.source_diff as module
    monkeypatch.setattr(module, '_structural', lambda *args: ast_records)
    before, after = 'int x;\nint z;\n', 'int y;\nint z;\n'
    patch, details = source_diff_details(before, after)
    assert details['effective_mode'] == expected_mode
    assert details['selection_reason'] == reason
    assert details['line_candidate_changed_lines'] == 2
    assert details['ast_candidate_changed_lines'] == (2 if expected_mode == 'ast' else 4)
    assert reconstruct(patch, 'before') == before
    assert reconstruct(patch, 'after') == after
