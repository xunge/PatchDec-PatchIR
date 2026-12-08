#!/usr/bin/env python3
"""Export source.diff, source_norm.diff and source_val_norm.diff to c/<id> folders.

Python standard library + clang/clang-format. Database is read-only. Keep existing
outputs. Full context is retained; ---/+++/@@ framing is omitted. Equal sources
produce an empty file. Final newline differences are ignored; no EOF markers.
source_norm.diff uses Clang raw lexing to remove comments and clang-format
to normalize layout, without preprocessing includes/macros or needing headers.
source_val_norm.diff uses paired variable renaming: Clang AST when available,
otherwise header-independent C syntax. Unsupported syntax is retained unchanged
in auto mode, with an explicit warning/audit. Its two source pairs and mapping
are also saved. See scripts/requirements-source.txt for optional parser packages.

Column autodetection: func -> func_after when both exist, otherwise
func_before -> func (the schema of the supplied vulnerability.db).
"""
import argparse
from collections import Counter
import difflib
import json
import os
import re
import subprocess
from pathlib import Path
import sqlite3
import sys
import tempfile


def identifier(name):
    return '"' + name.replace('"', '""') + '"'


# Permit direct script execution as well as package imports.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from patchdec_pipeline.source_diff import source_diff as _source_diff


def source_diff(before, after, mode='ast'):
    # Preserve this exporter's documented final-newline normalization.
    if not isinstance(before, str) or not isinstance(after, str):
        raise ValueError('source columns must contain TEXT, not NULL or BLOB')
    before = before if not before or before.endswith('\n') else before + '\n'
    after = after if not after or after.endswith('\n') else after + '\n'
    if before == after:
        return ''
    return _source_diff(before, after, mode)


def run_tool(command, source, timeout):
    result = subprocess.run(command, input=source, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, timeout=timeout)
    if result.returncode:
        raise ValueError(f'{command[0]} failed: ' + result.stderr.decode('utf-8', errors='replace')[:2000])
    return result


def normalize_source(source, clang='clang', formatter='clang-format', timeout=30):
    """Lex isolated C source, remove only comment spans, then format it.

    Raw lexing does not run the preprocessor, expand macros, read includes or
    require declarations. Clang locations are byte columns, not Unicode indices.
    Unexpected diagnostic/token output fails closed instead of guessing spans.
    """
    if not isinstance(source, str):
        raise ValueError('source columns must contain TEXT, not NULL or BLOB')
    data = source.replace('\r\n', '\n').replace('\r', '\n').encode('utf-8')
    if not data: return ''
    result = run_tool([clang, '-x', 'c', '-fsyntax-only', '-Xclang', '-dump-raw-tokens', '-'], data, timeout)
    dump = result.stderr.decode('utf-8')
    pattern = re.compile(r"([a-z_][a-z_0-9]*) '.*?'\t.*?Loc=<<stdin>:(\d+):(\d+)>\n", re.DOTALL)
    starts = [0]
    starts.extend(i + 1 for i, byte in enumerate(data) if byte == 10)
    tokens = []
    cursor = 0
    while cursor < len(dump):
        match = pattern.match(dump, cursor)
        if not match: raise ValueError('unsupported Clang raw-token output: ' + dump[cursor:cursor+160])
        kind, line, column = match.groups()
        line, column = int(line), int(column)
        if line < 1 or line > len(starts) or column < 1:
            raise ValueError('invalid Clang token location')
        offset = starts[line-1] + column-1
        if offset >= len(data) or (tokens and offset <= tokens[-1][1]):
            raise ValueError('non-monotonic Clang token locations')
        tokens.append((kind, offset))
        cursor = match.end()
    if not tokens or tokens[0][1] != 0:
        raise ValueError('Clang raw tokens do not cover source')
    pieces = []
    for index, (kind, start) in enumerate(tokens):
        end = tokens[index+1][1] if index+1 < len(tokens) else len(data)
        # A single space prevents token concatenation. In particular, inserting
        # newlines for multiline comments could accidentally end a #define.
        pieces.append(b' ' if kind == 'comment' else data[start:end])
    formatted = run_tool([formatter, '--assume-filename=source.c',
                          '--style={BasedOnStyle: LLVM, SortIncludes: false, ColumnLimit: 100, MaxEmptyLinesToKeep: 0}'],
                         b''.join(pieces), timeout).stdout.decode('utf-8')
    return formatted.strip() + '\n' if formatted.strip() else ''


def publish(output, text, overwrite):
    """Publish a complete file atomically; no-overwrite also handles races."""
    if output.is_symlink() or (output.exists() and not output.is_file()):
        raise ValueError(f'not a regular output file: {output}')
    if output.exists() and not overwrite:
        return False
    fd, name = tempfile.mkstemp(prefix='.source-diff-', dir=output.parent)
    staged = Path(name)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='') as stream:
            stream.write(text)
        if overwrite:
            os.replace(staged, output)
        else:
            try:
                os.link(staged, output)
            except FileExistsError:
                return False
        return True
    finally:
        staged.unlink(missing_ok=True)


def normalize_variable_pair(before_source_norm, after_source_norm, clang='clang',
                            formatter='clang-format', timeout=30, backend='auto'):
    """Jointly rename both normalized sources and verify AST binding preservation."""
    try:
        from .source_variable_norm import normalize_pair
    except ImportError:
        from source_variable_norm import normalize_pair
    if backend not in {'auto', 'clang', 'syntax'}:
        raise ValueError('unknown variable backend: ' + backend)
    clang_error = None
    if backend != 'syntax':
        try:
            left, right, audit = normalize_pair(before_source_norm, after_source_norm, clang, formatter,
                                               timeout, run_tool, normalize_source)
            audit['backend'] = 'clang'
            audit['normalization_applied'] = True
            audit['verification'] = 'Clang AST structure and declaration/reference bindings'
            return left, right, audit
        except ValueError as error:
            if backend == 'clang':
                raise
            clang_error = str(error)
    try:
        from .source_variable_syntax import normalize_pair as syntax_pair, SyntaxUnsupported
    except ImportError:
        from source_variable_syntax import normalize_pair as syntax_pair, SyntaxUnsupported
    try:
        left, right, audit = syntax_pair(before_source_norm, after_source_norm, clang, formatter,
                                        timeout, normalize_source)
        audit['normalization_applied'] = True
    except SyntaxUnsupported as error:
        if backend != 'auto':
            raise
        left, right = before_source_norm, after_source_norm
        audit = {'schema': 2, 'backend': 'unchanged', 'normalization_applied': False,
                 'binding_verified': False, 'before': [], 'after': [], 'matches': [],
                 'diagnostic': str(error), 'verification': 'no substitutions attempted; normalized source preserved verbatim'}
    if clang_error:
        audit['clang_diagnostic'] = clang_error
    return left, right, audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', type=Path, default=Path('/home/jiang/dataset/vulnerability.db'))
    parser.add_argument('--root', type=Path, default=Path('/home/jiang/dataset/vulnerability_objects/c'))
    parser.add_argument('--table', default='vulnerabilities')
    parser.add_argument('--before-column', help='explicit before-source column (set with --after-column)')
    parser.add_argument('--after-column', help='explicit after-source column (set with --before-column)')
    parser.add_argument('--clang', default='clang', help='Clang executable for raw lexing')
    parser.add_argument('--clang-format', default='clang-format', help='clang-format executable')
    parser.add_argument('--source-diff-mode', choices=('ast', 'line'), default='ast')
    parser.add_argument('--timeout', type=float, default=30, help='seconds per tool invocation')
    parser.add_argument('--variable-backend', choices=('auto', 'clang', 'syntax'), default='auto',
                        help='auto: Clang AST, then header-independent C syntax fallback')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--overwrite', dest='overwrite', action='store_true', help='replace existing diff and variable audit files')
    mode.add_argument('--no-overwrite', dest='overwrite', action='store_false', help='skip existing files (default)')
    parser.set_defaults(overwrite=False)
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error('--timeout must be positive')
    if bool(args.before_column) != bool(args.after_column):
        parser.error('--before-column and --after-column must be provided together')
    if not args.db.is_file() or not args.root.is_dir():
        parser.error('--db must be an existing database and --root an existing directory')
    counts = Counter()
    try:
        with sqlite3.connect(args.db.resolve().as_uri() + '?mode=ro', uri=True) as db:
            db.execute('PRAGMA query_only=ON')
            columns = {row[1] for row in db.execute(f'PRAGMA table_info({identifier(args.table)})')}
            if args.before_column:
                before, after = args.before_column, args.after_column
            elif {'func', 'func_after'} <= columns:
                before, after = 'func', 'func_after'
            elif {'func_before', 'func'} <= columns:
                before, after = 'func_before', 'func'
            else:
                raise ValueError('cannot detect source columns; specify --before-column and --after-column')
            if not {'id', before, after} <= columns:
                raise ValueError(f'missing required columns in {args.table}: id, {before}, {after}')
            print(f'[CONFIG] {args.table}: {before} -> {after}; overwrite={args.overwrite}')
            sql = (f'SELECT {identifier(before)}, {identifier(after)} FROM '
                   f'{identifier(args.table)} WHERE "id" = ? LIMIT 2')
            directories = sorted((p for p in args.root.iterdir()
                                  if p.name.isascii() and p.name.isdecimal()
                                  and p.is_dir() and not p.is_symlink()), key=lambda p: (int(p.name), p.name))
            for directory in directories:
                try:
                    pending = []
                    variable_files = ('source_val_norm.diff', 'before_source_norm.c', 'after_source_norm.c',
                                      'before_source_val_norm.c', 'after_source_val_norm.c', 'source_val_norm.map.json')
                    for filename in ('source.diff', 'source_norm.diff', *variable_files):
                        output = directory / filename
                        if output.is_symlink() or (output.exists() and not output.is_file()):
                            raise ValueError(f'not a regular output file: {output}')
                        if output.exists() and not args.overwrite:
                            counts['skipped'] += 1
                        else:
                            pending.append(output)
                    if not pending: continue
                    rows = db.execute(sql, (int(directory.name),)).fetchall()
                    if len(rows) != 1:
                        raise ValueError(f'expected one database row, found {len(rows)}')
                    norm_pair = None
                    norm_error = None
                    if any(p.name != 'source.diff' for p in pending):
                        try:
                            norm_pair = tuple(normalize_source(text, args.clang, args.clang_format, args.timeout)
                                              for text in rows[0])
                        except (ValueError, OSError, subprocess.TimeoutExpired) as error:
                            norm_error = error
                    for output in (p for p in pending if p.name in ('source.diff', 'source_norm.diff')):
                        try:
                            pair = rows[0]
                            if output.name == 'source_norm.diff':
                                if norm_error is not None:
                                    raise norm_error
                                pair = norm_pair
                            text = source_diff(*pair, mode=args.source_diff_mode)
                            status = 'generated' if publish(output, text, args.overwrite) else 'skipped'
                            counts[status] += 1
                            print(f'[{status.upper()}] {output}')
                        except (ValueError, OSError, subprocess.TimeoutExpired) as error:
                            counts['failed'] += 1
                            print(f'[ERROR] {output}: {error}', file=sys.stderr)
                    if any(p.name in variable_files for p in pending):
                        try:
                            if norm_error is not None:
                                raise norm_error
                            left, right, audit = normalize_variable_pair(
                                *norm_pair, args.clang, args.clang_format, args.timeout, args.variable_backend)
                            if audit['backend'] == 'unchanged':
                                counts['preserved'] += 1
                                print(f'[WARNING] id={directory.name}: variable normalization not applied; '
                                      f'source preserved unchanged: {audit["diagnostic"]}', file=sys.stderr)
                            artifacts = dict(zip(variable_files, (
                                source_diff(left, right, mode=args.source_diff_mode), *norm_pair, left, right,
                                json.dumps(audit, ensure_ascii=False, indent=2) + '\n')))
                            # Existing members must agree with freshly computed results;
                            # do not create a misleading mixed-generation audit bundle.
                            if not args.overwrite:
                                for filename, content in artifacts.items():
                                    path = directory / filename
                                    if path.exists() and path.read_text(encoding='utf-8') != content:
                                        raise ValueError(f'stale variable artifact {path}; use --overwrite')
                            for filename, content in artifacts.items():
                                output = directory / filename
                                if output not in pending:
                                    continue
                                status = 'generated' if publish(output, content, args.overwrite) else 'skipped'
                                counts[status] += 1
                                print(f'[{status.upper()}] {output}')
                        except (ValueError, OSError, subprocess.TimeoutExpired) as error:
                            counts['failed'] += 1
                            print(f'[ERROR] {directory}/source_val_norm.diff: {error}', file=sys.stderr)
                except (ValueError, OSError, sqlite3.Error, OverflowError) as error:
                    counts['failed'] += 1
                    print(f'[ERROR] id={directory.name}: {error}', file=sys.stderr)
    except (ValueError, OSError, sqlite3.Error) as error:
        print(f'[ERROR] {error}', file=sys.stderr)
        return 1
    print(f"generated={counts['generated']} skipped={counts['skipped']} failed={counts['failed']} preserved={counts['preserved']}")
    return int(counts['failed'] != 0)


if __name__ == '__main__':
    raise SystemExit(main())
