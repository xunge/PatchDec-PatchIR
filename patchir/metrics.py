"""Metrics with explicit label denominators; text equality is not a proof."""
def changed_lines(diff):
    return sum(line.startswith(('+', '-')) and not line.startswith(('+++', '---'))
               for line in diff.splitlines())


def measure(raw, normalized, label='unknown'):
    r, p = changed_lines(raw), changed_lines(normalized)
    equal = not normalized
    return {'raw_diff_lines': r, 'patchir_diff_lines': p, 'equal': equal,
            'diff_reduction': (1-p/r) if r else None,
            'irrelevant_difference_reduction': (1-p/r) if r and label=='equivalent' else None,
            'label': label,
            'patch_detected': not equal if label=='different' else None,
            'false_merge': equal if label=='different' else None,
            'false_split': not equal if label=='equivalent' else None,
            'semantic_preservation_rate': None,
            'verification': 'LLVM verifier only; no general equivalence oracle'}


def summarize(rows):
    good = [r for r in rows if r['status']=='ok']
    different = [r for r in good if r['label']=='different']
    equivalent = [r for r in good if r['label']=='equivalent']
    optimization = [r for r in good if r.get('optimization_pair')]
    ratio = lambda items, key: sum(bool(r[key]) for r in items)/len(items) if items else None
    failed = len(rows)-len(good)
    return {'total':len(rows), 'successful':len(good), 'failed':failed,
            'failure_rate':failed/len(rows) if rows else None,
            'false_merge_rate':ratio(different,'false_merge'),
            'false_split_rate':ratio(equivalent,'false_split'),
            'patch_detection_rate':ratio(different,'patch_detected'),
            'semantic_preservation_rate':None,
            'optimization_consistency':ratio(optimization,'equal'),
            'denominators':{'different':len(different),'equivalent':len(equivalent),
                            'optimization':len(optimization)},
            'normalization_seconds':sum(r['normalization_seconds'] for r in good),
            'unsupported_rate':ratio(good,'unsupported_normalization'),
            'cases':rows}
