#!/usr/bin/env python3
"""Generate main-function objdump listings and full-context assembly diffs.

Outputs: before_COMPILER_oN.asm, after_COMPILER_oN.asm,
         diffCOMPILER_oN_asm.diff (COMPILER=gcc/clang, N=0..3).
Only existing immediate numeric-ID directories are processed. No-overwrite is
per output file; use --overwrite to refresh all artifacts after inputs change.
Requires Python standard library and GNU-compatible objdump, no LLVM plugin.
Only <symbol> headings and assembly instructions are emitted. Instruction
addresses and raw bytes are omitted; operands are not semantically normalized.
"""
import argparse
from collections import Counter, defaultdict
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys

# Reuse the exact full-context/headerless diff and atomic publication policy.
try:
    from .generate_source_diffs import source_diff, publish
except ImportError:
    from generate_source_diffs import source_diff, publish

OBJECT = re.compile(r'^(before|after)_(gcc|clang)(?:[_-].*)?[_-]o([0-3])\.o$')
SYMBOL = r'@("(?:[^"\\]|\\[0-9A-Fa-f]{2})*"|[-\w.$]+)'
HEADER = re.compile(r'^\s*[0-9a-fA-F]+ <(.+)>:\s*$')
INSTRUCTION = re.compile(r'^\s*[0-9a-fA-F]+:\s*(.*?)\s*$')
COLD = r'\.cold(?:\.\d+)?'
CLONE = r'(?:\.(?:isra|constprop)\.\d+)+'


def llvm_name(name):
    if not name.startswith('"'):
        return name
    value = re.sub(rb'\\([0-9A-Fa-f]{2})', lambda m: bytes([int(m[1], 16)]),
                   name[1:-1].encode('utf-8'))
    return value.decode('utf-8')


def ir_target(path):
    text = path.read_text(encoding='utf-8')
    definitions = {llvm_name(n) for n in re.findall(r'^define[^\n]*?' + SYMBOL + r'\(', text, re.M)}
    retained = set()
    for match in re.finditer(r'@llvm\.(?:compiler\.)?used\s*=.*?section\s+"llvm.metadata"', text, re.S):
        retained.update(llvm_name(n) for n in re.findall(SYMBOL, match[0]))
    retained &= definitions
    if len(retained) == 1:
        return next(iter(retained))
    if not retained and len(definitions) == 1:
        return next(iter(definitions))
    return None


def target_name(directory, side, compiler, level, explicit, db):
    if explicit:
        return explicit
    preferred = [directory/f'{side}_{compiler}_o{level}.ll',
                 directory/f'{side}_clang_o{level}.ll']
    paths = list(dict.fromkeys(preferred + sorted(directory.glob(f'{side}_clang_o*.ll'))))
    for path in paths:
        if path.is_file():
            name = ir_target(path)
            if name:
                return name
    if db is not None:
        rows = db.execute('SELECT func_name FROM vulnerabilities WHERE id=? LIMIT 2',
                          (int(directory.name),)).fetchall()
        if len(rows) == 1 and isinstance(rows[0][0], str) and rows[0][0].strip():
            return rows[0][0].strip()
    return None


def disassembly_blocks(text):
    """Remove address columns and trailing # comments from objdump assembly."""
    blocks = []
    current = None
    for line in text.splitlines():
        match = HEADER.fullmatch(line)
        if match:
            current = [match[1], [f'<{match[1]}>']]
            blocks.append(current)
        elif line.startswith('Disassembly of section '):
            current = None
        elif current is not None and line.strip():
            instruction = INSTRUCTION.fullmatch(line)
            if not instruction or not instruction[1]:
                raise ValueError(f'unrecognized objdump instruction line: {line!r}')
            assembly = instruction[1].partition('#')[0].rstrip()
            if assembly:
                current[1].append(assembly)
    return blocks


def select_function(text, target):
    blocks = disassembly_blocks(text)
    names = {name for name, _ in blocks}
    # With no metadata, only a truly unique function is a safe fallback.
    if target is None:
        roots = {re.sub(COLD + r'$', '', name) for name in names if not re.search(r'\+0x[0-9a-fA-F]+$', name)}
        if len(roots) != 1:
            raise ValueError('cannot identify main function; provide --function or LLVM/DB metadata')
        target = next(iter(roots))
    if target in names:
        selected = target
    else:
        clones = {re.sub(COLD + r'$', '', name) for name in names
                  if re.fullmatch(re.escape(target) + CLONE + '(?:' + COLD + ')?', name)}
        if len(clones) != 1:
            raise ValueError(f'function {target!r} missing or ambiguous (clones={sorted(clones)}); use --function')
        selected = next(iter(clones))
    # Cold fragments belong to this function. Do not include unrelated callees
    # or guess among multiple compiler-generated specialized variants.
    accepted = re.compile(re.escape(selected) + '(?:' + COLD + r')?(?:\+0x[0-9a-fA-F]+)?')
    chosen = [(name, lines) for name, lines in blocks if accepted.fullmatch(name)]
    if not chosen:
        raise ValueError(f'no disassembly for {selected}')
    seen = Counter(name for name, _ in chosen)
    if any(count > 1 for count in seen.values()):
        raise ValueError(f'duplicate symbol sections for {selected}; cannot select unambiguously')
    chosen.sort(key=lambda item: (item[0] != selected, item[0]))
    return '\n\n'.join('\n'.join(lines).rstrip() for _, lines in chosen) + '\n', selected


def disassemble(obj, target, executable, timeout):
    # -z prevents objdump from replacing zero-byte runs with "...".
    result = subprocess.run([executable, '-d', '--disassemble-zeroes',
                             '--no-show-raw-insn', str(obj.resolve())],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            encoding='utf-8', errors='replace', timeout=timeout,
                            env={**os.environ, 'LC_ALL': 'C'})
    if result.returncode:
        raise ValueError(f'objdump failed for {obj}: {result.stderr.strip()}')
    if result.stderr.strip():
        print(f'[OBJDUMP] {obj}: {result.stderr.strip()}', file=sys.stderr)
    return select_function(result.stdout, target)


def check_output(path):
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError(f'not a regular output file: {path}')


def process_pair(directory, compiler, level, inputs, args, db):
    paths = {side: directory/f'{side}_{compiler}_o{level}.asm' for side in ('before', 'after')}
    patch = directory/f'diff{compiler}_o{level}_asm.diff'
    for path in [*paths.values(), patch]:
        check_output(path)
    if not args.overwrite and all(p.exists() for p in [*paths.values(), patch]):
        return Counter(skipped=3)
    listings, pending = {}, []
    for side, output in paths.items():
        if output.exists() and not args.overwrite:
            listings[side] = output.read_text(encoding='utf-8')
            continue
        candidates = inputs.get((side, compiler, level), [])
        if len(candidates) != 1:
            raise ValueError(f'{side}/{compiler}/O{level}: expected one object, found {len(candidates)}')
        target = target_name(directory, side, compiler, level, args.function, db)
        listings[side], selected = disassemble(candidates[0], target, args.objdump, args.timeout)
        print(f'[FUNCTION] {candidates[0].name}: {selected}')
        pending.append((output, listings[side]))
    counts = Counter(skipped=2-len(pending))
    if args.overwrite or not patch.exists():
        pending.append((patch, source_diff(listings['before'], listings['after'])))
    else:
        counts['skipped'] += 1
    # Finish extraction of both sides before publishing. A failed extraction
    # never replaces existing asm or diff with an empty/partial listing.
    for output, content in pending:
        status = 'generated' if publish(output, content, args.overwrite) else 'skipped'
        counts[status] += 1
        print(f'[{status.upper()}] {output}')
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path('/home/jiang/dataset/vulnerability_objects/c'))
    parser.add_argument('--db', type=Path, default=Path('/home/jiang/dataset/vulnerability.db'), help='read-only fallback for func_name')
    parser.add_argument('--objdump', default='objdump', help='GNU-compatible objdump executable')
    parser.add_argument('--function', help='explicit symbol for every selected object (usually use with --id)')
    parser.add_argument('--id', dest='ids', action='append', type=int, help='only process this ID; repeatable')
    parser.add_argument('--timeout', type=float, default=60)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--overwrite', action='store_true', dest='overwrite')
    mode.add_argument('--no-overwrite', action='store_false', dest='overwrite')
    parser.set_defaults(overwrite=False)
    args = parser.parse_args()
    if not args.root.is_dir() or args.timeout <= 0:
        parser.error('--root must exist and --timeout must be positive')
    counts = Counter()
    db = None
    try:
        if args.db.is_file():
            db = sqlite3.connect(args.db.resolve().as_uri() + '?mode=ro', uri=True)
            db.execute('PRAGMA query_only=ON')
        directories = sorted((p for p in args.root.iterdir() if p.is_dir() and not p.is_symlink()
                              and p.name.isascii() and p.name.isdecimal()), key=lambda p: (int(p.name), p.name))
        if args.ids:
            directories = [p for p in directories if int(p.name) in args.ids]
            missing = set(args.ids) - {int(p.name) for p in directories}
            if missing:
                raise ValueError(f'ID directories missing: {sorted(missing)}')
        for directory in directories:
            inputs = defaultdict(list)
            for path in sorted(directory.glob('*.o')):
                match = OBJECT.fullmatch(path.name)
                if match and path.is_file():
                    side, compiler, level = match.groups()
                    inputs[side, compiler, int(level)].append(path)
            for compiler in ('gcc', 'clang'):
                for level in range(4):
                    if not any((side, compiler, level) in inputs or
                               (directory/f'{side}_{compiler}_o{level}.asm').exists() for side in ('before', 'after')):
                        counts['absent_pairs'] += 1
                        continue
                    try:
                        counts.update(process_pair(directory, compiler, level, inputs, args, db))
                    except (ValueError, OSError, sqlite3.Error, subprocess.TimeoutExpired, OverflowError) as error:
                        counts['failed_pairs'] += 1
                        print(f'[ERROR] id={directory.name}/{compiler}/O{level}: {error}', file=sys.stderr)
    except (ValueError, OSError, sqlite3.Error) as error:
        print(f'[ERROR] {error}', file=sys.stderr)
        return 1
    finally:
        if db is not None:
            db.close()
    print(' '.join(f'{key}={counts[key]}' for key in ('generated', 'skipped', 'absent_pairs', 'failed_pairs')))
    return int(counts['failed_pairs'] != 0)


if __name__ == '__main__':
    raise SystemExit(main())
