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
