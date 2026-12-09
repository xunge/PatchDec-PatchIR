"""Exact deterministic shortest insert/delete line patches (Hirschberg LCS)."""

def _row(a, b):
    row = [0] * (len(b) + 1)
    for x in a:
        old = row
        row = [0]
        for j, y in enumerate(b):
            row.append(old[j] + 1 if x == y else max(old[j+1], row[-1]))
    return row


def _lcs(a, b):
    if not a or not b:
        return []
    if len(a) == 1:
        return [a[0]] if a[0] in b else []
    mid = len(a)//2
    left, right = _row(a[:mid], b), _row(a[mid:][::-1], b[::-1])
    split = max(range(len(b)+1), key=lambda j: left[j]+right[len(b)-j])
    return _lcs(a[:mid], b[:split]) + _lcs(a[mid:], b[split:])


def minimal_diff(before: str, after: str) -> str:
    a, b = before.splitlines(keepends=True), after.splitlines(keepends=True)
    i = j = 0
    out = []
    for common in _lcs(a, b):
        while a[i] != common:
            out.append('-' + a[i]); i += 1
        while b[j] != common:
            out.append('+' + b[j]); j += 1
        out.append(' ' + common); i += 1; j += 1
    out.extend('-' + line for line in a[i:])
    out.extend('+' + line for line in b[j:])
    return ''.join(out)


def edit_distance(before: str, after: str) -> int:
    a, b = before.splitlines(keepends=True), after.splitlines(keepends=True)
    return len(a)+len(b)-2*_row(a,b)[-1]
