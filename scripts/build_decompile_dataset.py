#!/usr/bin/env python3
"""Build Clang O1 assembly-to-source_norm.diff JSONL and project-held-out splits.

The requested output contains ALL eligible samples. Sibling .train.jsonl and
.validation.jsonl files are the separate training inputs. No LLVM/Clang runtime
is needed; only Python's standard library. Inputs and database are read-only.
"""
import argparse
from collections import Counter, defaultdict
from contextlib import closing, ExitStack
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import statistics
import sys
import tempfile


INSTRUCTION = 'Given the before and after assembly, reconstruct and output the complete C source code unified diff.'


def digest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def pair_digest(before, after):
    return digest(json.dumps([before, after], ensure_ascii=False))


def prompt(before, after):
    return f'{INSTRUCTION}\n[BEFORE ASM]\n{before.rstrip()}\n\n[AFTER ASM]\n{after.rstrip()}\n'


def read_text(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f'missing or non-regular input: {path.name}')
    return path.read_text(encoding='utf-8')


def scan(root, db_path):
    rows, skipped = [], []
    seen_ids = set()
    with closing(sqlite3.connect(db_path.resolve().as_uri() + '?mode=ro', uri=True)) as db:
        db.execute('PRAGMA query_only=ON')
        columns = {r[1] for r in db.execute('PRAGMA table_info(vulnerabilities)')}
        if not {'id', 'repo_name'} <= columns:
            raise ValueError('vulnerabilities must contain id and repo_name')
        if {'func', 'func_after'} <= columns:
            before_col, after_col = 'func', 'func_after'
        elif {'func_before', 'func'} <= columns:
            before_col, after_col = 'func_before', 'func'
        else:
            raise ValueError('cannot detect before/after source columns')
        directories = sorted((p for p in root.iterdir() if p.name.isascii() and p.name.isdecimal()
                              and p.is_dir() and not p.is_symlink()), key=lambda p: (int(p.name), p.name))
        for directory in directories:
            key = int(directory.name)
            if key in seen_ids:
                raise ValueError(f'duplicate numeric ID directory: {key}')
            seen_ids.add(key)
            counts = [int(m[1]) for p in directory.glob('patchir_o1_*.diff')
                      if (m := re.fullmatch(r'patchir_o1_(\d+)\.diff', p.name)) and p.is_file()]
            reason = None
            if 0 in counts:
                reason = 'patchir_o1_zero'
            elif not counts:
                reason = 'missing_patchir_o1'
            elif len(counts) != 1:
                reason = 'ambiguous_patchir_o1'
            if reason:
                skipped.append({'id': key, 'reason': reason})
                continue
            try:
                result = db.execute(f'SELECT repo_name, "{before_col}", "{after_col}" '
                                    'FROM vulnerabilities WHERE id=? LIMIT 2', (key,)).fetchall()
                if len(result) != 1:
                    raise ValueError('expected exactly one database record')
                repo, source_before, source_after = result[0]
                if not isinstance(repo, str) or not repo.strip():
                    raise ValueError('missing project name; cannot guarantee project isolation')
                if not all(isinstance(s, str) and s.strip() for s in (source_before, source_after)):
                    raise ValueError('missing database source text')
                before = read_text(directory / 'before_clang_o1.asm')
                after = read_text(directory / 'after_clang_o1.asm')
                target = read_text(directory / 'source_norm.diff')
                if not before.strip() or not after.strip():
                    raise ValueError('empty ASM input')
                if not target.strip():
                    raise ValueError('empty source_norm.diff')
                rows.append({'id': key, 'directory': str(directory), 'repo_name': repo.strip(),
                             'project': repo.strip().casefold().rstrip('/').removesuffix('.git'),
                             'lines': max(sum(bool(l.strip()) for l in s.splitlines())
                                          for s in (source_before, source_after)),
                             'source_hash': pair_digest(source_before.strip(), source_after.strip()),
                             'asm_hash': digest(prompt(before, after)), 'target_hash': digest(target),
                             'identical_asm': before.rstrip() == after.rstrip(), 'patchir_changed_lines': counts[0]})
            except (ValueError, OSError, UnicodeError) as error:
                skipped.append({'id': key, 'reason': 'invalid_input', 'detail': str(error)})
    return rows, skipped


def assign_splits(rows, ratio):
    """Keep whole projects AND duplicate input/source pairs together.

    Greedily add shorter components while reducing distance to the requested ID
    quota. No partial project selection, random ordering or sequence truncation.
    """
    if not rows:
        raise ValueError('no eligible samples')
    parent = list(range(len(rows)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def union(i, j):
        a, b = find(i), find(j)
        if a != b:
            parent[max(a, b)] = min(a, b)

    for field in ('project', 'source_hash', 'asm_hash'):
        owners = {}
        for i, row in enumerate(rows):
            value = row[field]
            if value in owners:
                union(i, owners[value])
            else:
                owners[value] = i
    groups = defaultdict(list)
    for i, row in enumerate(rows):
        groups[find(i)].append(row)
    if len(groups) < 2:
        raise ValueError('fewer than two independent project/duplicate components; cannot split without leakage')
    ranked = sorted(groups.values(), key=lambda group: (
        statistics.mean(r['lines'] for r in group), max(r['lines'] for r in group),
        min(r['id'] for r in group)))
    quota = max(1, min(len(rows) - 1, int(len(rows) * ratio + 0.5)))
    validation = set()
    for group in ranked:
        size = len(validation) + len(group)
        if size < len(rows) and abs(size - quota) < abs(len(validation) - quota):
            validation.update(r['id'] for r in group)
    if not validation:
        group = min(ranked, key=lambda g: (abs(len(g) - quota), statistics.mean(r['lines'] for r in g), min(r['id'] for r in g)))
        validation.update(r['id'] for r in group)
    training = {r['id'] for r in rows} - validation
    for field in ('project', 'source_hash', 'asm_hash'):
        left = {r[field] for r in rows if r['id'] in training}
        right = {r[field] for r in rows if r['id'] in validation}
        if left & right:
            raise ValueError(f'split leakage detected: {field}')
    return sorted(training), sorted(validation)


def output_paths(output):
    if output.suffix != '.jsonl':
        raise ValueError('--output must end in .jsonl')
    stem = output.stem
    result = {'all': output}
    for key, suffix in [('train', '.train.jsonl'), ('validation', '.validation.jsonl'),
                        ('train_ids', '.train_ids.json'), ('validation_ids', '.validation_ids.json'),
                        ('manifest', '.manifest.jsonl'), ('skipped', '.skipped.jsonl'), ('report', '.split.json')]:
        result[key] = output.with_name(stem + suffix)
    return result


def check_outputs(paths, overwrite):
    for path in paths.values():
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise ValueError(f'not a regular output: {path}')
        if path.exists() and not overwrite:
            raise ValueError(f'output already exists: {path}; use --overwrite')


def line_summary(rows):
    values = sorted(r['lines'] for r in rows)
    return {'ids': len(rows), 'projects': len({r['project'] for r in rows}),
            'mean_function_lines': round(statistics.mean(values), 2),
            'median_function_lines': statistics.median(values),
            'p90_function_lines': values[math.ceil(len(values) * 0.9) - 1],
            'max_function_lines': max(values)}


def write_dataset(rows, skipped, training, validation, paths, ratio, overwrite):
    val_ids = set(validation)
    report = {'schema': 1, 'input_variant': 'clang_o1', 'target': 'source_norm.diff',
              'combined_file_contains': 'all samples; use .train.jsonl and .validation.jsonl for separate splits',
              'requested_validation_ratio': ratio, 'actual_validation_ratio': len(validation) / len(rows),
              'line_metric': 'max(before, after) nonblank physical source lines from database; a simplicity proxy, not complexity proof',
              'selection': 'whole project/duplicate components ranked by mean function lines; greedily approach ID quota',
              'train': line_summary([r for r in rows if r['id'] not in val_ids]),
              'validation': line_summary([r for r in rows if r['id'] in val_ids]),
              'train_projects': sorted({r['project'] for r in rows if r['id'] not in val_ids}),
              'validation_projects': sorted({r['project'] for r in rows if r['id'] in val_ids}),
              'project_overlap': [], 'exact_asm_pair_overlap': 0, 'exact_source_pair_overlap': 0,
              'skipped': dict(Counter(r['reason'] for r in skipped)),
              'identical_before_after_asm_ids': [r['id'] for r in rows if r['identical_asm']],
              'outputs': {k: str(v) for k, v in paths.items()}}
    paths['all'].parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.decompile-dataset-', dir=paths['all'].parent) as tmp:
        staged = {k: Path(tmp) / v.name for k, v in paths.items()}
        with ExitStack() as stack:
            streams = {k: stack.enter_context(staged[k].open('w', encoding='utf-8', newline=''))
                       for k in ('all', 'train', 'validation', 'manifest')}
            split_lines = Counter()
            for index, row in enumerate(rows, 1):
                directory = Path(row['directory'])
                source = prompt(read_text(directory / 'before_clang_o1.asm'), read_text(directory / 'after_clang_o1.asm'))
                target = read_text(directory / 'source_norm.diff')
                if digest(source) != row['asm_hash'] or digest(target) != row['target_hash']:
                    raise ValueError(f'input changed while generating ID {row["id"]}; rerun')
                split = 'validation' if row['id'] in val_ids else 'train'
                payload = json.dumps({'source': source, 'target': target, 'category': 'decompile'}, ensure_ascii=False) + '\n'
                streams['all'].write(payload)
                streams[split].write(payload)
                split_lines[split] += 1
                streams['manifest'].write(json.dumps({**row, 'split': split, 'all_line': index,
                                                      'split_line': split_lines[split]}, ensure_ascii=False) + '\n')
        for key, data in [('train_ids', training), ('validation_ids', validation), ('report', report)]:
            staged[key].write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        staged['skipped'].write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in skipped), encoding='utf-8')
        check_outputs(paths, overwrite)
        for key, path in paths.items():
            if overwrite:
                os.replace(staged[key], path)
            else:
                # Refuse a concurrent creator instead of silently replacing its output.
                os.link(staged[key], path)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path('/home/jiang/dataset/vulnerability_objects/c'))
    parser.add_argument('--db', type=Path, default=Path('/home/jiang/dataset/vulnerability.db'))
    parser.add_argument('--output', type=Path, default=Path('/home/jiang/dataset/vulnerability_objects/train_input/only_decompile_patch_source_norm.jsonl'))
    parser.add_argument('--validation-ratio', type=float, default=0.1)
    parser.add_argument('--overwrite', action='store_true', help='replace all generated artifacts')
    args = parser.parse_args()
    if not args.root.is_dir() or not args.db.is_file() or not 0 < args.validation_ratio < 1:
        parser.error('root/database must exist and validation ratio must be between 0 and 1')
    try:
        paths = output_paths(args.output)
        check_outputs(paths, args.overwrite)
        rows, skipped = scan(args.root, args.db)
        training, validation = assign_splits(rows, args.validation_ratio)
        report = write_dataset(rows, skipped, training, validation, paths, args.validation_ratio, args.overwrite)
        print(json.dumps({k: report[k] for k in ('train', 'validation', 'skipped')}, ensure_ascii=False, indent=2))
        print(f'All samples: {paths["all"]}')
        return 0
    except (ValueError, OSError, sqlite3.Error, UnicodeError) as error:
        print(f'[ERROR] {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
