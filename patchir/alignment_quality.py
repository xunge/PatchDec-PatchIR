"""Audit correspondence separately from presentation cost and equivalence."""
from collections import Counter

from .match_features import padding_layouts
from .presentation import model_function_text


def assess(before, unaligned, named, aligned, maps, evidence, cost):
    """Choose only between two layouts of the SAME name correspondence.

    The unaligned cost is diagnostic, never permission to discard a mapping.
    A shorter diff cannot prove that two values correspond. Both selectable
    candidates retain all instructions, edges and operands (LLVM verified).
    """
    index = lambda m: {f['name']: f for f in m['functions']}
    old, raw, names, layout = map(index, (before, unaligned, named, aligned))
    quality, use_names = {}, set()

    def unresolved(f):
        return sorted({name for b in f['regions'] for n in b['instructions']
                       for r in n['operand_refs'] for name in r.get('unresolved_globals',
                           [r['text']] if r.get('global_content') == 'unavailable' else [])})

    for name in sorted(old.keys() & raw.keys()):
        a, b = old[name], raw[name]
        error = None
        try:
            left = model_function_text(a)
            costs = {key: cost(left, model_function_text(f)) for key, f in
                     [('unaligned', b), ('names_only', names[name]), ('aligned', layout[name])]}
        except ValueError as exc:
            # A valid LLVM module may have overlapping type/value names that
            # the deliberately simpler model renderer cannot represent. Audit
            # unavailability instead of breaking compare or --lossless.
            error = str(exc)
            costs = dict.fromkeys(('unaligned', 'names_only', 'aligned'))
        # Ties retain established layout behavior, including shared exits.
        choice = 'names_only' if error is None and costs['names_only'] < costs['aligned'] else 'aligned'
        if choice == 'names_only':
            use_names.add(name)
        costs['selected'] = costs[choice]
        mapping = maps.get(name, {})
        nodes = lambda f: [n for bb in f['regions'] for n in bb['instructions'] if n['name']]
        old_nodes = {n['name']: n for n in nodes(a)}
        new_nodes = nodes(b)
        old_regions = {bb['name'] for bb in a['regions']}
        target = lambda value: mapping.get(value, value)  # identical-input no-op
        unmatched_nodes = sum(target(n['name']) not in old_nodes for n in new_nodes)
        unmatched_blocks = sum(target(bb['name']) not in old_regions for bb in b['regions'])
        reasons = Counter(e['reason'] for e in evidence if e['function'] == name and 'reason' in e)
        address_changes = []
        for n in new_nodes:
            prior = old_nodes.get(target(n['name']), {})
            x, y = prior.get('model_address'), n.get('model_address')
            if x and y and any(x[k] != y[k] for k in ('offset', 'index_bits', 'address_space')):
                address_changes.append({'before': prior['id'], 'after': n['id'],
                    'before_address': x, 'after_address': y})
        orders = [[bb['name'] for bb in f['regions']] for f in (names[name], layout[name])]
        quality[name] = {
            'model_changed_lines': costs, 'selected_layout': choice,
            'model_cost_available': error is None, 'model_cost_error': error,
            'selection_reason': ('model unavailable; retain structural layout' if error else
                                 'lowest model cost among verified layouts of the same correspondence'),
            'regressed': costs['selected'] > costs['unaligned'] if error is None else None,
            'unmatched_instructions': unmatched_nodes, 'named_instructions': len(new_nodes),
            'matched_ssa_values':len(new_nodes)-unmatched_nodes,
            'ssa_identity_retention_rate':1-unmatched_nodes/len(new_nodes) if new_nodes else 1,
            'matched_regions':len(b['regions'])-unmatched_blocks,
            'rejected_region_candidates':sum(e['function']==name and e['kind']=='region_rejected' for e in evidence),
            'matching_protocol':'control-context-v1',
            'unmatched_instruction_ratio': unmatched_nodes/len(new_nodes) if new_nodes else 0,
            'unmatched_regions': unmatched_blocks, 'regions': len(b['regions']),
            'unmatched_region_ratio': unmatched_blocks/len(b['regions']) if b['regions'] else 0,
            'moved_regions': sum(x != y for x, y in zip(*orders)) if choice == 'aligned' else 0,
            'evidence_reasons': dict(sorted(reasons.items())),
            'padding_layouts': sorted(padding_layouts(a, b)),
            'matched_address_changes': address_changes,
            'unresolved_globals': {'before': unresolved(a), 'after': unresolved(b)},
            'equivalence_proof': False,
        }
    return quality, use_names
