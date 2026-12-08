"""Lossless full-context SOURCE diffs with conservative tree-sitter C anchors.

Each record is a space, plus or minus followed by an original source line.
There are no headers or EOF markers; keep line endings when replaying records.
Nonempty inputs must end in LF: this protocol cannot encode arbitrary pairs of
unterminated final lines without changing source or adding EOF metadata.
"""
from difflib import SequenceMatcher

SOURCE_DIFF_VERSION = 'tree-sitter-c-minimal-v3'


def _line_diff(left, right):
    out = []
    for tag, a, b, c, d in SequenceMatcher(None, left, right, autojunk=False).get_opcodes():
        if tag == 'equal':
            out.extend(' ' + s for s in left[a:b])
        else:
            out.extend('-' + s for s in left[a:b])
            out.extend('+' + s for s in right[c:d])
    return out


def _parse(source):
    from tree_sitter import Language, Parser
    import tree_sitter_c
    data = source.encode('utf-8')
    root = Parser(Language(tree_sitter_c.language())).parse(data).root_node
    if root.has_error or root.end_byte != len(data):
        raise ValueError('C parser reported an error, missing node, or incomplete coverage')
    # A translation unit containing no declaration/function is not a reliable C anchor.
    if data.strip() and not root.named_children:
        raise ValueError('C parser produced no complete declarations')
    return root


def _children(node, lines, lo, hi):
    """Select nonoverlapping, complete nodes occupying their own source lines.

    Descend through inline compound openings (``if (...) {``) to retain the
    enclosing header and closing brace as the container's own prefix/suffix.
    """
    result = []
    def visit(child):
        start = child.start_point.row
        end = child.end_point.row + (child.end_point.column != 0)
        if lo <= start < end <= hi:
            first = lines[start].encode('utf-8')[:child.start_point.column]
            last = lines[end - 1].encode('utf-8')[child.end_point.column:] if child.end_point.column else b''
            if not first.strip() and not last.strip():
                result.append((child, start, end))
                return
        if child.type in ('compound_statement', 'function_definition', 'else_clause'):
            for sub in child.named_children:
                visit(sub)
    for child in node.named_children:
        visit(child)
    return result


def _compound_interiors(node, lines, lo, hi):
    """Keep parsed body delimiters outside local matching, including empty bodies.

    Else clauses may share a line with the previous body's closing brace; their
    interiors remain disjoint. Single-line bodies cannot be split losslessly.
    """
    def bodies(parent):
        if parent.type == 'compound_statement':
            return [parent]
        found = []
        for child in parent.named_children:
            if child.type == 'compound_statement':
                found.append(child)
            elif child.type == 'else_clause':
                found.extend(bodies(child))
        return found
    result = []
    for body in bodies(node):
        start, end = body.start_point.row + 1, body.end_point.row
        if not (lo < start <= end < hi):
            return None
        opening = lines[start - 1].encode('utf-8')[body.start_point.column:]
        closing = lines[end].encode('utf-8')[:body.end_point.column]
        if opening.strip() != b'{' or closing.strip() != b'}':
            return None
        result.append((start, end))
    return result or None


def _structural(a, b, left, right, alo, ahi, blo, bhi):
    ac = _children(a, left, alo, ahi)
    bc = _children(b, right, blo, bhi)
    if not ac or not bc:
        abody = _compound_interiors(a, left, alo, ahi)
        bbody = _compound_interiors(b, right, blo, bhi)
        if abody is not None and bbody is not None and len(abody) == len(bbody):
            out = []
            ai, bi = alo, blo
            for (s, e), (t, u) in zip(abody, bbody):
                out.extend(_line_diff(left[ai:s], right[bi:t]))
                out.extend(_line_diff(left[s:e], right[t:u]))
                ai, bi = e, u
            out.extend(_line_diff(left[ai:ahi], right[bi:bhi]))
            return out
        # No line-aligned complete body boundary: conservative local fallback.
        return _line_diff(left[alo:ahi], right[blo:bhi])
    keys = lambda nodes, lines: [(n.type, ''.join(lines[s:e])) for n, s, e in nodes]
    out = []
    ai, bi = alo, blo
    for tag, i, j, k, l in SequenceMatcher(None, keys(ac, left), keys(bc, right), autojunk=False).get_opcodes():
        ast = ac[i][1] if i < len(ac) else ahi
        bst = bc[k][1] if k < len(bc) else bhi
        out.extend(_line_diff(left[ai:ast], right[bi:bst]))
        aa, bb = ac[i:j], bc[k:l]
        if tag == 'equal':
            # Include inter-node trivia, without allowing it to match across nodes.
            for (an, s, e), (bn, t, u) in zip(aa, bb):
                out.extend(_line_diff(left[max(ai, ast):s], right[max(bi, bst):t]))
                out.extend(' ' + line for line in left[s:e])
                ai, bi = e, u
        elif tag == 'replace' and len(aa) == len(bb) and all(x[0].type == y[0].type for x, y in zip(aa, bb)):
            ai, bi = ast, bst
            for (an, s, e), (bn, t, u) in zip(aa, bb):
                out.extend(_line_diff(left[ai:s], right[bi:t]))
                out.extend(_structural(an, bn, left, right, s, e, t, u))
                ai, bi = e, u
        else:
            ae = aa[-1][2] if aa else ast
            be = bb[-1][2] if bb else bst
            # A changed child run can contain intact lines even when node
            # counts/types differ. Preserve those using a local line candidate.
            out.extend(_line_diff(left[ast:ae], right[bst:be]))
            ai, bi = ae, be
    out.extend(_line_diff(left[ai:ahi], right[bi:bhi]))
    return out


def _roundtrips(patch, before, after):
    records = patch.splitlines(keepends=True)
    return (all(record and record[0] in ' +-' for record in records)
            and ''.join(record[1:] for record in records if record[0] != '+') == before
            and ''.join(record[1:] for record in records if record[0] != '-') == after)


def source_diff_details(before, after, mode='ast'):
    if mode not in ('ast', 'line'):
        raise ValueError('source diff mode must be ast or line')
    if not isinstance(before, str) or not isinstance(after, str):
        raise ValueError('source columns must contain TEXT')
    if any(text and not text.endswith('\n') for text in (before, after)):
        raise ValueError('source diff requires LF-terminated nonempty inputs (no EOF marker protocol)')
    left, right = before.splitlines(keepends=True), after.splitlines(keepends=True)
    line_patch = ''.join(_line_diff(left, right))
    if not _roundtrips(line_patch, before, after):
        raise ValueError('source diff cannot represent these line boundaries losslessly')
    changed = lambda patch: sum(record[0] in '+-' for record in patch.splitlines(keepends=True))
    line_count = changed(line_patch)
    details = {'requested_mode': mode, 'effective_mode': 'line', 'version': SOURCE_DIFF_VERSION,
               'fallback_reason': None, 'line_candidate_changed_lines': line_count,
               'ast_candidate_changed_lines': None, 'selected_changed_lines': line_count,
               'selection_reason': 'explicit_line_mode'}
    if mode == 'line':
        return line_patch, details
    try:
        a, b = _parse(before), _parse(after)
    except (ImportError, ValueError, UnicodeError) as exc:
        details.update(fallback_reason=str(exc), selection_reason='ast_unavailable')
        return line_patch, details
    ast_patch = ''.join(_structural(a, b, left, right, 0, len(left), 0, len(right)))
    if not _roundtrips(ast_patch, before, after):
        details.update(fallback_reason='structural diff roundtrip failed',
                       selection_reason='ast_roundtrip_failed')
        return line_patch, details
    ast_count = changed(ast_patch)
    details['ast_candidate_changed_lines'] = ast_count
    if ast_count <= line_count:
        details.update(effective_mode='ast', selected_changed_lines=ast_count,
                       selection_reason='ast_fewer_changed_lines' if ast_count < line_count
                       else 'ast_tie_structural_disambiguation')
        return ast_patch, details
    details['selection_reason'] = 'line_fewer_changed_lines'
    return line_patch, details


def source_diff(before, after, mode='ast'):
    return source_diff_details(before, after, mode)[0]
