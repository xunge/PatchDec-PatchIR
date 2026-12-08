#!/usr/bin/env python3
"""Generate complete main-function PatchIR diffs for same-build Clang pairs.

Each immediate child directory of --root is a dataset sample. Inputs are
before_clang_oN.ll / after_clang_oN.ll; output is
patchir_oN_CHANGED_LINES.diff, N=0..3. CHANGED_LINES counts added plus removed
lines, excluding unchanged context and diff headers.
Uses the final model view with complete function context and no diff headers.
An unchanged function produces an empty diff, which incremental mode preserves.
No audit files or intermediate PIR files are retained in the dataset.
Incremental mode skips a level if any patchir_oN_<digits>.diff already exists.
Legacy patchir_oN.diff files do not count as outputs in the new naming scheme.
Regeneration publishes the new result before removing older numbered results
for that level. Failed generation leaves existing results intact.
Workers process distinct (sample directory, optimization level) pairs; only
the parent prints progress. --workers 1 uses serial execution. Toolchain checks
are lazy and cached per worker, so skipped outputs do not require LLVM.

Examples (from any working directory):
    python3 /path/to/PatchIR/scripts/generate_dataset_diffs.py --workers 4 --incremental
    python3 /path/to/PatchIR/scripts/generate_dataset_diffs.py --no-incremental
"""

import argparse
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from functools import lru_cache
import multiprocessing
import os
from pathlib import Path
import re
import sys
import tempfile

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))

from patchir.driver import PatchIRError, Toolchain, function_diff


@lru_cache(maxsize=1)
def checked_toolchain(plugin, opt, timeout):
    tc = Toolchain(plugin, opt, timeout)
    tc.check()
    return tc


def process_pair(directory, level, plugin, opt, timeout, incremental):
    """One independent output; no shared temporary files or worker logging."""
    before = directory / f'before_clang_o{level}.ll'
    after = directory / f'after_clang_o{level}.ll'
    try:
        pattern = re.compile(rf'patchir_o{level}_[0-9]+\.diff')
        existing = sorted(
            path for path in directory.glob(f'patchir_o{level}_*.diff')
            if pattern.fullmatch(path.name)
        )
        for path in existing:
            if path.is_symlink() or not path.is_file():
                raise PatchIRError(f'output must be a regular, non-symlink file: {path}')
        if incremental and existing:
            return 'skipped', '[SKIP] exists: ' + ', '.join(map(str, existing))
        if not before.exists() and not after.exists():
            return 'absent', f'[SKIP] no Clang O{level} pair: {directory}'
        if not before.is_file() or not after.is_file():
            missing = [str(p) for p in (before, after) if not p.is_file()]
            raise PatchIRError('missing input: ' + ', '.join(missing))
        tc = checked_toolchain(plugin, opt, timeout)
        # Determine the filename after generation; publish on the same filesystem.
        with tempfile.TemporaryDirectory(prefix=f'.patchir-o{level}-', dir=directory) as td:
            staged = Path(td) / 'function.diff'
            result = function_diff(tc, before, after, staged)
            changed = result['changed_lines']
            output = directory / f'patchir_o{level}_{changed}.diff'
            if output.is_symlink() or (output.exists() and not output.is_file()):
                raise PatchIRError(f'output must be a regular, non-symlink file: {output}')
            staged.replace(output)
        # This worker touches only its own optimization level's numbered results.
        for path in existing:
            if path != output:
                path.unlink()
        return 'generated', (f'[OK] {output} | function={result["function"]} '
                             f'| changed_lines={result["changed_lines"]}')
    except (PatchIRError, OSError, ValueError) as error:
        return 'failed', f'[ERROR] {directory.name}/O{level}: {error}'


def run_jobs(jobs, workers, options):
    if workers == 1:
        for directory, level in jobs:
            yield process_pair(directory, level, *options)
        return
    # Bound outstanding work rather than enqueue the entire dataset at once.
    jobs = iter(jobs)
    with ProcessPoolExecutor(max_workers=workers,
                             mp_context=multiprocessing.get_context('spawn')) as pool:
        pending = {}
        exhausted = False
        while pending or not exhausted:
            while not exhausted and len(pending) < 2 * workers:
                try:
                    directory, level = next(jobs)
                except StopIteration:
                    exhausted = True
                    break
                future = pool.submit(process_pair, directory, level, *options)
                pending[future] = (directory, level)
            if not pending:
                break
            completed, _ = wait(pending, return_when=FIRST_COMPLETED)
            for future in completed:
                directory, level = pending.pop(future)
                try:
                    result = future.result()
                except Exception as error:
                    result = ('failed', f'[ERROR] {directory.name}/O{level}: worker failed: {error}')
                yield result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        '--root', type=Path,
        default=Path('/home/jiang/dataset/vulnerability_objects/c'),
        help='dataset root; process each immediate child directory',
    )
    parser.add_argument(
        '--incremental', action=argparse.BooleanOptionalAction, default=True,
        help='skip a level with an existing patchir_oN_<digits>.diff, including '
             'empty files (default: enabled); --no-incremental regenerates and '
             'replaces numbered results for that level',
    )
    parser.add_argument('--workers', type=int, default=min(4, os.cpu_count() or 1),
                        help='parallel worker processes (default: min(4, CPU count)); 1 runs serially')
    parser.add_argument('--plugin', type=Path, default=PROJECT / 'build/PatchIR.so')
    parser.add_argument('--opt', default='opt')
    parser.add_argument('--timeout', type=int, default=120,
                        help='timeout in seconds per LLVM subprocess')
    args = parser.parse_args()
    if args.workers <= 0:
        parser.error('--workers must be positive')
    if args.timeout <= 0:
        parser.error('--timeout must be positive')

    root = args.root.expanduser().resolve()
    if not root.is_dir():
        parser.error(f'dataset directory not found: {root}')

    counts = dict(generated=0, skipped=0, absent=0, failed=0)
    try:
        directories = sorted(
            (path for path in root.iterdir() if path.is_dir()),
            key=lambda path: path.name,
        )
        jobs = []
        for directory in directories:
            if directory.is_symlink():
                print(f'[SKIP] symlink directory: {directory}', file=sys.stderr)
                continue
            jobs.extend((directory, level) for level in range(4))
        options = (args.plugin.expanduser().resolve(), args.opt, args.timeout, args.incremental)
        for status, message in run_jobs(jobs, min(args.workers, max(1, len(jobs))), options):
            counts[status] += 1
            print(message, file=sys.stderr if status == 'failed' else sys.stdout, flush=True)
    except KeyboardInterrupt:
        print('[ERROR] interrupted; completed outputs are retained for incremental restart', file=sys.stderr)
        return 130
    except (OSError, RuntimeError) as error:
        print(f'[ERROR] dataset traversal or process pool failed: {error}', file=sys.stderr)
        return 1

    print(f'generated={counts["generated"]} skipped_existing={counts["skipped"]} '
          f'absent_pairs={counts["absent"]} failed={counts["failed"]}', flush=True)
    if not counts['generated'] and not counts['skipped'] and not counts['failed']:
        print('[ERROR] no Clang input pairs or existing outputs found', file=sys.stderr)
        return 1
    return 1 if counts['failed'] else 0


if __name__ == '__main__':
    sys.exit(main())
