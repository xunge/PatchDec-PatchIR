"""Conservative, paired C variable alpha-renaming using Clang JSON ASTs.

Only declaration-bound source tokens are rewritten. Matching is an explainable
heuristic, not a proof that two versions compute the same result. Each rewrite
is independently checked by reparsing and comparing the entire AST modulo
source locations, process-local IDs and the requested declaration names.
"""
from collections import Counter, defaultdict
import json
import re


VARIABLES = {'VarDecl', 'ParmVarDecl'}


def type_name(node):
    typ = node.get('type', {})
    return typ.get('desugaredQualType', typ.get('qualType', ''))


def category(node):
    typ = type_name(node)
    plain = re.sub(r'\b(const|volatile|restrict)\b', '', typ).strip()
    if re.search(r'\(\s*\*[^)]*\)\s*\(', plain):
        return 'fnptr'
    initializer = (node.get('inner') or [{}])[0]
    while initializer.get('kind') in {'ImplicitCastExpr', 'ParenExpr'}:
        initializer = (initializer.get('inner') or [{}])[0]
    if re.fullmatch(r'char\s*(\*|\[[^]]*\])', plain) and initializer.get('kind') == 'StringLiteral':
        return 'str'
    if '[' in plain and not re.search(r'\(\s*\*', plain):
        return 'arr'
    if '*' in plain:
        return 'ptr'
    if plain == '_Bool':
        return 'flag'
    if re.search(r'\b(float|double|_Float\d+)\b', plain):
        return 'float'
    if plain.startswith('enum '):
        return 'enum'
    if plain.startswith('struct '):
        return 'obj'
    if plain.startswith('union '):
        return 'union'
    if re.fullmatch(r'(?:(?:unsigned|signed|short|long|int|char|__int128)\s*)+', plain):
        return 'int'
    return 'var'


def parse(source, clang, timeout, run_tool):
    # Reject preprocessing rather than silently normalizing only its active arm,
    # or letting the AST read arbitrary includes from isolated dataset snippets.
    if re.search(r'^\s*(?:#|%:|\?\?=)', source, re.M):
        raise ValueError('variable normalization requires standalone C without preprocessor directives')
    result = run_tool([clang, '-x', 'c', '-std=gnu11', '-fsyntax-only',
                       '-Werror=implicit-function-declaration', '-Xclang', '-ast-dump=json', '-'],
                      source.encode('utf-8'), timeout)
    try:
        tree = json.loads(result.stdout)
    except (ValueError, UnicodeError) as error:
        raise ValueError('invalid Clang JSON AST') from error
    return tree


def collect(tree, source):
    data = source.encode('utf-8')
    records = []

    def visit(node, owner='', scope=()):
        kind = node.get('kind')
        if kind == 'FunctionDecl':
            owner = node.get('name', '')
            scope = ()
        if kind in {'CompoundStmt', 'ForStmt', 'IfStmt', 'WhileStmt', 'SwitchStmt'}:
            scope = (*scope, kind)
        if kind in VARIABLES and node.get('name') and 'offset' in node.get('loc', {}):
            # External symbols are observable linkage, not disposable local names.
            if node.get('storageClass') != 'extern' and (owner or node.get('storageClass') == 'static'):
                if node.get('previousDecl'):
                    raise ValueError('variable redeclarations are not supported')
                records.append({'id': node['id'], 'original': node['name'],
                                'type': type_name(node), 'kind': kind, 'owner': owner,
                                'scope': scope, 'category': ('' if owner else 'g_') + category(node),
                                'offset': node['loc']['offset'], 'node': node, 'spans': [], 'uses': []})
        for child in node.get('inner', []):
            visit(child, owner, scope)

    visit(tree)
    records.sort(key=lambda r: r['offset'])
    by_id = {r['id']: r for r in records}

    def add_span(record, location):
        if 'spellingLoc' in location or 'expansionLoc' in location or 'offset' not in location:
            raise ValueError('macro-expanded or missing variable location')
        start, size = location['offset'], location.get('tokLen', 0)
        if data[start:start + size] != record['original'].encode('utf-8'):
            raise ValueError('variable token does not match its AST declaration')
        record['spans'].append((start, start + size))

    for record in records:
        add_span(record, record['node']['loc'])

    def shape(node):
        kind = node.get('kind', '')
        ref = node.get('referencedDecl', {})
        return (kind, node.get('opcode', ''), node.get('value', ''),
                ref.get('name', '') if ref.get('kind') not in VARIABLES else '<variable>',
                tuple(shape(c) for c in node.get('inner', [])))

    def uses(node, parents=()):
        ref = node.get('referencedDecl', {})
        if node.get('kind') == 'DeclRefExpr' and ref.get('id') in by_id:
            record = by_id[ref['id']]
            add_span(record, node['range']['begin'])
            meaningful = [(p, index) for p, index in parents
                          if p.get('kind') not in {'ImplicitCastExpr', 'ParenExpr'}]
            if meaningful:
                parent, index = meaningful[-1]
                record['uses'].append((index, shape(parent)))
        for index, child in enumerate(node.get('inner', [])):
            uses(child, (*parents, (node, index)))

    uses(tree)
    for record in records:
        record['signature'] = tuple(sorted(record['uses'], key=repr))
    return records


def match_variables(left, right, identical):
    if identical:
        return [(i, i, 'identical-source') for i in range(len(left))]
    matches, used_left, used_right = [], set(), set()

    def unique_pass(key, reason):
        ls, rs = defaultdict(list), defaultdict(list)
        for i, record in enumerate(left):
            if i not in used_left:
                ls[key(record)].append(i)
        for j, record in enumerate(right):
            if j not in used_right:
                rs[key(record)].append(j)
        for signature, indices in ls.items():
            candidates = rs.get(signature, [])
            if signature is not None and len(indices) == len(candidates) == 1:
                i, j = indices[0], candidates[0]
                used_left.add(i)
                used_right.add(j)
                matches.append((i, j, reason))

    def compatible(r):
        return r['owner'], r['kind'], r['scope'], r['type'], r['category'], r['node'].get('storageClass')

    unique_pass(lambda r: (*compatible(r), r['original']), 'unique-name-type-scope')
    unique_pass(lambda r: (*compatible(r), r['signature']) if r['signature'] else None,
                'unique-type-scope-use-context')
    return sorted(matches)


def ast_signature(tree, replacements):
    """Full AST comparison, including reference IDs, modulo intended names."""
    ids = {}

    def clean(value):
        if isinstance(value, list):
            return [clean(v) for v in value]
        if isinstance(value, dict):
            renamed = replacements.get(value.get('id'))
            result = {}
            for key, child in value.items():
                if key in {'loc', 'range'}:
                    continue
                if renamed is not None and key in {'name', 'mangledName'}:
                    child = renamed
                result[key] = clean(child)
            return result
        if isinstance(value, str) and re.fullmatch(r'0x[0-9a-f]+', value):
            # Only AST pointer IDs have this form in Clang's JSON C AST.
            return ('ast-id', ids.setdefault(value, len(ids)))
        return value

    return clean(tree)


def normalize_pair(before, after, clang, formatter, timeout, run_tool, format_source):
    sources = (before, after)
    trees = [parse(s, clang, timeout, run_tool) for s in sources]
    records = [collect(t, s) for t, s in zip(trees, sources)]
    left, right = records
    matches = match_variables(left, right, before == after)
    # Reserve both inputs' identifiers (including functions/types/macros) so a
    # new name cannot capture an existing binding. Identical original variable
    # names are reserved too; output is deterministic, not necessarily idempotent.
    reserved = set(re.findall(r'\b[A-Za-z_]\w*\b', before + '\n' + after))
    counters = Counter()

    def allocate(record):
        prefix = record['category']
        while True:
            counters[prefix] += 1
            name = f'{prefix}{counters[prefix]}'
            if name not in reserved:
                reserved.add(name)
                record['normalized'] = name
                return

    for record in left:
        allocate(record)
    for i, j, _ in matches:
        right[j]['normalized'] = left[i]['normalized']
    for record in right:
        if 'normalized' not in record:
            allocate(record)
    outputs = []
    for source, tree, variables in zip(sources, trees, records):
        edits = {}
        for record in variables:
            for span in record['spans']:
                if span in edits and edits[span] != record['normalized']:
                    raise ValueError('conflicting AST variable bindings')
                edits[span] = record['normalized']
        data = source.encode('utf-8')
        previous = len(data)
        for (start, end), name in sorted(edits.items(), reverse=True):
            if end > previous:
                raise ValueError('overlapping variable edits')
            data = data[:start] + name.encode('utf-8') + data[end:]
            previous = start
        output = format_source(data.decode('utf-8'), clang, formatter, timeout)
        rewritten = parse(output, clang, timeout, run_tool)
        names = {r['id']: r['normalized'] for r in variables}
        if ast_signature(tree, names) != ast_signature(rewritten, {}):
            raise ValueError('renamed AST differs beyond variable names: binding/structure verification failed')
        if len({r['normalized'] for r in variables}) != len(variables):
            raise ValueError('normalized variable names are not unique')
        outputs.append(output)
    if len({i for i, _, _ in matches}) != len(matches) or len({j for _, j, _ in matches}) != len(matches):
        raise ValueError('cross-version matching is not one-to-one')
    for i, j, _ in matches:
        if left[i]['normalized'] != right[j]['normalized']:
            raise ValueError('matched variables have different normalized names')

    def public(record):
        return {key: record[key] for key in ('original', 'normalized', 'type', 'kind', 'owner', 'scope', 'offset')}

    audit = {'schema': 1, 'binding_verified': True,
             'matching': 'conservative heuristic; not a cross-version equivalence proof',
             'before': [public(r) for r in left], 'after': [public(r) for r in right],
             'matches': [{'before': public(left[i]), 'after': public(right[j]), 'reason': reason}
                         for i, j, reason in matches]}
    return *outputs, audit
