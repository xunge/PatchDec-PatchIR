"""Pair-specific matching hints. Never rewrite executable instructions."""


def padding_layouts(before, after):
    """Named records whose old fields survive at exactly the same byte offsets.

    Equal size alone is insufficient: a real field migration may reuse an old
    offset. Require an ordered inclusion of offset/type/size triples. Nested
    type changes and ambiguous zero-sized fields deliberately fail closed.
    """
    def fields(layout):
        return [(f['offset'], f['type'], f['size']) for f in layout['fields']]

    def included(a, b):
        if len(set(a)) != len(a) or len(set(b)) != len(b):
            return False
        it = iter(b)
        return all(any(x == y for y in it) for x in a)

    result = set()
    for name, a in before.get('record_layouts', {}).items():
        b = after.get('record_layouts', {}).get(name)
        if not b or a == b or a['size'] != b['size'] or a['alignment'] != b['alignment']:
            continue
        af, bf = fields(a), fields(b)
        if included(af, bf) or included(bf, af):
            result.add(name)
    return result


def use_padding_addresses(before, after):
    """Use LLVM byte offsets only for proven padding insertions/deletions.

    This proves a layout relationship, not that loads or fields are equivalent.
    SSA base dependencies, types, flags and control context still participate.
    """
    records = padding_layouts(before, after)
    for f in (before, after):
        for b in f['regions']:
            for n in b['instructions']:
                a = n.get('model_address')
                if not a or n.get('model_source_type') not in records:
                    continue
                n['match_shape'] = repr(('padding-address', n['type'],
                    n.get('address_value_type'), a['offset'], a['index_bits'],
                    a['address_space'], a['inbounds']))
                # Only the private prepared copy is changed. The original
                # GEP indices remain in text/operands and in the LLVM module.
                n['operand_refs'] = [n['operand_refs'][0],
                    {'kind': 'constant', 'uid': '', 'text': str(a['offset'])}]
    return sorted(records)
