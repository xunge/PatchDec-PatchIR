"""Header-independent C syntax normalization; not a C type/semantic checker.

Resolve explicit local declarations through lexical scopes. Unresolved external
names, members, type names and ambiguous preprocessor declarations are retained.
Reject parse errors instead of using Tree-sitter's error recovery as a binding.
"""
from collections import Counter, defaultdict
import re

try:
    from .source_variable_norm import category, match_variables
except ImportError:
    from source_variable_norm import category, match_variables


class SyntaxUnsupported(ValueError):
    """Syntax requires unavailable macro/build context; preserve it in auto mode."""


def parser():
    try:
        from tree_sitter import Language, Parser
        import tree_sitter_c
    except ImportError as error:
        raise ValueError('isolated C requires tree-sitter and tree-sitter-c; install '
                         'with: python3 -m pip install -r scripts/requirements-source.txt') from error
    return Parser(Language(tree_sitter_c.language()))


def walk(node):
    yield node
    for child in node.named_children:
        yield from walk(child)


def parse(source, engine):
    tree = engine.parse(source.encode('utf-8'))
    if tree.root_node.has_error:
        errors = [n for n in walk(tree.root_node) if n.type == 'ERROR' or n.is_missing]
        loc = errors[0].start_point if errors else tree.root_node.start_point
        raise SyntaxUnsupported(f'C syntax parse error at line {loc.row + 1}, column {loc.column + 1}')
    return tree


def text(node):
    return node.text.decode('utf-8') if node is not None else ''


def span(node):
    return node.start_byte, node.end_byte


def declarator_name(node):
    if node is None:
        return None
    if node.type == 'identifier':
        return node
    child = node.child_by_field_name('declarator')
    if child is not None:
        return declarator_name(child)
    if node.type == 'parenthesized_declarator' and len(node.named_children) == 1:
        return declarator_name(node.named_children[0])
    return None


def collect(tree):
    records, refs, blocked, declared = [], [], set(), set()
    # Macro replacement bodies are opaque text. Do not rename any variable whose
    # spelling is present there; its use could otherwise be left unreplaced.
    for node in walk(tree.root_node):
        if node.type in {'preproc_arg', 'preproc_def', 'preproc_function_def',
                         'type_definition', 'enum_specifier', 'struct_specifier', 'union_specifier'}:
            blocked.update(re.findall(r'\b[A-Za-z_]\w*\b', text(node)))

    def add(declaration, declarator, owner, scopes, kind):
        name = declarator_name(declarator)
        if name is None:
            raise SyntaxUnsupported('unsupported C declarator')
        declared.add(span(name))
        # Function prototypes do not introduce local object variables.
        path = [n.type for n in walk(declarator)]
        nearest = name.parent
        while nearest is not None and nearest.type == 'parenthesized_declarator':
            nearest = nearest.parent
        if nearest is not None and nearest.type == 'function_declarator' and kind != 'ParmVarDecl':
            blocked.add(text(name))
            return
        storage = next((text(n) for n in declaration.named_children if n.type == 'storage_class_specifier'), '')
        if storage == 'extern':
            blocked.add(text(name))
            return
        typ = text(declaration.child_by_field_name('type'))
        qualifiers = ' '.join(text(n) for n in declaration.named_children if n.type == 'type_qualifier')
        raw = declarator.text
        relative_start, relative_end = name.start_byte - declarator.start_byte, name.end_byte - declarator.start_byte
        abstract = (raw[:relative_start] + raw[relative_end:]).decode('utf-8')
        dtype = (qualifiers + ' ' + typ + ' ' + abstract).strip()
        # Declarator syntax supplies pointer/array information even without typedef definitions.
        if 'function_declarator' in path:
            cat = 'fnptr'
        elif 'pointer_declarator' in path:
            cat = 'ptr'
        elif 'array_declarator' in path:
            cat = 'arr'
        else:
            cat = category({'type': {'qualType': typ}})
        if typ in {'bool', '_Bool'}:
            cat = 'flag' if cat not in {'ptr', 'arr'} else cat
        if re.fullmatch(r'u?int(?:8|16|32|64)_t|size_t|ssize_t', typ) and cat == 'var':
            cat = 'int'
        parent = declarator.parent
        initializer = parent.child_by_field_name('value') if parent and parent.type == 'init_declarator' else None
        if typ == 'char' and cat in {'ptr', 'arr'} and initializer and initializer.type == 'string_literal':
            cat = 'str'
        records.append({'id': len(records), 'original': text(name), 'type': dtype,
                        'kind': kind, 'owner': owner, 'scope': tuple(s[0] for s in scopes),
                        'scope_ids': tuple(s[1] for s in scopes), 'category': cat,
                        'offset': name.start_byte, 'node': {'storageClass': storage},
                        'spans': [span(name)], 'uses': [], 'signature': ()})

    def visit(node, owner='', scopes=()):
        if node.type == 'function_definition':
            decl = node.child_by_field_name('declarator')
            name = declarator_name(decl)
            if name is None:
                raise SyntaxUnsupported('unsupported function declarator')
            owner = text(name)
            scopes = (('function', node.start_byte),)
            fn_decl = next((n for n in walk(decl) if n.type == 'function_declarator'), None)
            params = fn_decl.child_by_field_name('parameters') if fn_decl else None
            if params is None:
                raise SyntaxUnsupported('unsupported function parameter list')
            for param in params.named_children:
                if param.type == 'parameter_declaration':
                    d = param.child_by_field_name('declarator')
                    if d:
                        add(param, d, owner, scopes, 'ParmVarDecl')
            for param in params.named_children:
                if param.type == 'parameter_declaration':
                    d = param.child_by_field_name('declarator')
                    if d:
                        visit(d, owner, scopes)
            visit(node.child_by_field_name('body'), owner, scopes)
            return
        if not owner:
            for child in node.named_children:
                visit(child)
            return
        if node.type in {'compound_statement', 'for_statement'}:
            scopes = (*scopes, (node.type, node.start_byte))
        if node.type == 'declaration':
            for decl in node.children_by_field_name('declarator'):
                d = decl.child_by_field_name('declarator') if decl.type == 'init_declarator' else decl
                add(node, d, owner, scopes, 'VarDecl')
        if node.type == 'identifier':
            # Type names and field names have distinct CST types. Labels are
            # statement_identifier. Preprocessor identifiers are not C variable uses.
            p = node.parent
            directive = False
            while p is not None and p.type not in {'compound_statement', 'function_definition'}:
                if p.type.startswith('preproc_'):
                    # Ordinary C statements inside #if remain eligible.
                    condition = p.child_by_field_name('condition') or p.child_by_field_name('name')
                    if p.type in {'preproc_def', 'preproc_function_def', 'preproc_call'} or (
                            condition and condition.start_byte <= node.start_byte < condition.end_byte):
                        directive = True
                        break
                p = p.parent
            if not directive:
                refs.append((node, owner, tuple(s[1] for s in scopes)))
        # Do not interpret prototype parameter names as references to locals.
        if node.type in {'parameter_list', 'type_definition', 'struct_specifier', 'union_specifier', 'enum_specifier'}:
            blocked.update(text(n) for n in walk(node) if n.type == 'identifier')
            return
        for child in node.named_children:
            visit(child, owner, scopes)

    visit(tree.root_node)
    groups = defaultdict(list)
    for r in records:
        groups[r['owner'], r['scope_ids'], r['original']].append(r)
    for (_, _, name), group in groups.items():
        if len(group) > 1:
            # Includes mutually exclusive #if declarations: no configuration is assumed.
            blocked.add(name)
    records = [r for r in records if r['original'] not in blocked]
    bindings = {}
    for node, owner, scope in refs:
        if span(node) in declared:
            continue
        candidates = [r for r in records if r['owner'] == owner and r['original'] == text(node)
                      and scope[:len(r['scope_ids'])] == r['scope_ids'] and r['offset'] < node.start_byte]
        if not candidates:
            continue
        record = max(candidates, key=lambda r: len(r['scope_ids']))
        record['spans'].append(span(node))
        bindings[span(node)] = record
        parent = node.parent
        # Local syntax role is intentionally weaker than type-resolved Clang AST context.
        context = (parent.type, tuple(c.type for c in parent.children),
                   next((i for i, c in enumerate(parent.children) if c == node), -1),
                   text(parent.child_by_field_name('operator')))
        record['uses'].append(context)
    for record in records:
        record['signature'] = tuple(sorted(record['uses'], key=repr))
    return records, bindings, sorted(blocked)


def signature(node, replacements):
    if not node.children:
        return node.type, replacements.get(span(node), text(node))
    return node.type, tuple(signature(c, replacements) for c in node.children)


def normalize_pair(before, after, clang, formatter, timeout, format_source):
    engine = parser()
    sources = (before, after)
    trees = [parse(s, engine) for s in sources]
    gathered = [collect(t) for t in trees]
    left, right = (g[0] for g in gathered)
    matches = match_variables(left, right, before == after)
    reserved = set(re.findall(r'\b[A-Za-z_]\w*\b', before + '\n' + after))
    counter = Counter()

    def allocate(record):
        prefix = record['category']
        while True:
            counter[prefix] += 1
            name = f'{prefix}{counter[prefix]}'
            if name not in reserved:
                reserved.add(name)
                record['normalized'] = name
                break

    for r in left:
        allocate(r)
    for i, j, _ in matches:
        right[j]['normalized'] = left[i]['normalized']
    for r in right:
        if 'normalized' not in r:
            allocate(r)
    outputs = []
    for source, tree, (records, bindings, _) in zip(sources, trees, gathered):
        edits = {pos: r['normalized'] for r in records for pos in r['spans']}
        data = source.encode('utf-8')
        for (start, end), replacement in sorted(edits.items(), reverse=True):
            data = data[:start] + replacement.encode('utf-8') + data[end:]
        output = format_source(data.decode('utf-8'), clang, formatter, timeout)
        new_tree = parse(output, engine)
        if signature(tree.root_node, edits) != signature(new_tree.root_node, {}):
            raise ValueError('C syntax changed beyond requested variable substitutions')
        new_records, new_bindings, _ = collect(new_tree)
        if [r['normalized'] for r in records] != [r['original'] for r in new_records]:
            raise ValueError('C declaration correspondence changed after renaming')
        old_index = {r['id']: i for i, r in enumerate(records)}
        new_index = {r['id']: i for i, r in enumerate(new_records)}
        if [old_index[r['id']] for _, r in sorted(bindings.items())] != [
                new_index[r['id']] for _, r in sorted(new_bindings.items())]:
            raise ValueError('C lexical variable binding changed after renaming')
        outputs.append(output)

    def public(r):
        return {k: r[k] for k in ('original', 'normalized', 'type', 'kind', 'owner', 'scope', 'offset')}

    audit = {'schema': 2, 'backend': 'syntax', 'binding_verified': True,
             'verification': 'C syntax and explicit lexical bindings; no type checking or macro expansion',
             'matching': 'conservative heuristic; not a cross-version equivalence proof',
             'before': [public(r) for r in left], 'after': [public(r) for r in right],
             'preserved_ambiguous_names': sorted(set(gathered[0][2] + gathered[1][2])),
             'matches': [{'before': public(left[i]), 'after': public(right[j]), 'reason': reason}
                         for i, j, reason in matches]}
    return *outputs, audit
