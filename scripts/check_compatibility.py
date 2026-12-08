#!/usr/bin/env python3
"""Compare stable v0.1/v0.2 outputs on repository fixtures without changing inputs."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

TEXT_ARTIFACTS = (
    'before.pir', 'after.pir', 'after.unaligned.pir', 'patch.diff', 'llvm.diff',
    'unaligned.diff', 'before.functions.txt', 'after.functions.txt', 'functions.diff',
)
ANALYSIS_ARTIFACTS = ('before.pir.json', 'after.pir.json', 'after.unaligned.pir.json')


def artifacts_equal(left, right, *, drop=()):
    """Only explicitly named top-level JSON fields may be excluded."""
    if not drop:
        return left.read_bytes() == right.read_bytes()
    a, b = json.loads(left.read_text()), json.loads(right.read_text())
    for key in drop:
        a.pop(key, None)
        b.pop(key, None)
    return a == b


def cli(root, *args):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith('PATCHIR_') and k != 'PYTHONPATH'}
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    process = subprocess.run(
        [sys.executable, '-B', '-m', 'patchir', '--plugin', str(root/'build/PatchIR.so'),
         *map(str, args)], cwd=root, env=env, capture_output=True, text=True, timeout=180,
    )
    if process.returncode:
        raise RuntimeError(f'{root.name}: {args[0]} exited {process.returncode}: {process.stderr}')
    return json.loads(process.stdout)


def pairs(root):
    yield 'example', root/'examples/before.ll', root/'examples/after.ll'
    fixtures = root/'tests/fixtures'
    before_paths = set(fixtures.rglob('before*.ll'))
    # Include missing-before pairs too: a reduced corpus must not look green.
    for after in fixtures.rglob('after*.ll'):
        before_paths.add(after.with_name('before' + after.name[len('after'):]))
    for before in sorted(before_paths):
        after = before.with_name('after' + before.name[len('before'):])
        yield str(before.relative_to(fixtures)), before, after


def check_pair(reference, candidate, before, after, directory):
    failures, checks = [], 0

    def check(left, right, name, drop=()):
        nonlocal checks
        checks += 1
        if not artifacts_equal(left, right, drop=drop):
            failures.append(name)

    for raw in (False, True):
        mode = 'raw' if raw else 'default'
        extra = ['--raw'] if raw else []
        outputs = []
        for index, root in enumerate((reference, candidate)):
            output = directory/f'{index}-{mode}'; outputs.append(output)
            cli(root, 'compare', before, after, '-o', output, *extra)
            cli(root, 'normalize', before, '-o', directory/f'{index}-{mode}.pir', *extra)
        a, b = outputs
        check(directory/f'0-{mode}.pir', directory/f'1-{mode}.pir', mode+'/normalize')
        for name in TEXT_ARTIFACTS + ('alignment.json', 'diagnostics.json'):
            check(a/name, b/name, mode+'/'+name)
        for name in ANALYSIS_ARTIFACTS:
            check(a/name, b/name, mode+'/'+name, ('native_stages',))
        check(a/'metrics.json', b/'metrics.json', mode+'/metrics',
              ('normalization_seconds', 'alignment_seconds'))

    for lossless in (False, True):
        mode = 'lossless' if lossless else 'model'
        extra = ['--lossless'] if lossless else []
        results = []
        for index, root in enumerate((reference, candidate)):
            results.append(cli(root, 'function-diff', before, after, '-o',
                               directory/f'{index}-{mode}.diff', *extra))
        check(directory/f'0-{mode}.diff', directory/f'1-{mode}.diff', mode+'/diff')
        checks += 1
        if any(results[0][key] != results[1][key] for key in ('function', 'scope', 'changed_lines')):
            failures.append(mode+'/summary')

    for index, root in enumerate((reference, candidate)):
        self_dir = directory/f'{index}-self'
        result = cli(root, 'compare', before, before, '-o', self_dir)
        self_diff = directory/f'{index}-self.diff'
        function = cli(root, 'function-diff', before, before, '-o', self_diff)
        checks += 1
        if result['patchir_diff_lines'] or function['changed_lines'] or self_diff.read_bytes():
            failures.append(f'{index}/self')
    return checks, failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True, help='JSON report outside both project trees')
    args = parser.parse_args()
    reference, candidate, output = (p.resolve() for p in (args.reference, args.candidate, args.output))
    if any(output == root or root in output.parents for root in (reference, candidate)):
        parser.error('report must be outside both project trees')
    for root in (reference, candidate):
        if not (root/'build/PatchIR.so').is_file():
            parser.error(f'missing built plugin: {root}')
    rows = []
    with tempfile.TemporaryDirectory(prefix='patchir-compat-') as tmp:
        for index, (name, before, after) in enumerate(pairs(reference)):
            directory = Path(tmp)/str(index); directory.mkdir()
            try:
                missing = [str(path) for path in (before, after) if not path.is_file()]
                if missing:
                    raise ValueError('missing pair inputs: ' + ', '.join(missing))
                checks, failures = check_pair(reference, candidate, before, after, directory)
                row = {'pair': name, 'checks': checks, 'differences': failures, 'ok': not failures}
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
                row = {'pair': name, 'checks': 0, 'ok': False, 'error': str(error)}
            rows.append(row)
            print(f"{'OK' if row['ok'] else 'FAIL'} {name}", flush=True)
    report = {'reference': str(reference), 'candidate': str(candidate), 'pairs': len(rows),
              'checks': sum(row['checks'] for row in rows),
              'failed': sum(not row['ok'] for row in rows), 'results': rows,
              'excluded': {'analysis': ['native_stages'],
                           'metrics': ['normalization_seconds', 'alignment_seconds'],
                           'artifacts': ['experiment.json (replaced by run.json)']}}
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.compat-', dir=output.parent) as tmp:
        staged = Path(tmp)/'report.json'
        staged.write_text(json.dumps(report, indent=2, ensure_ascii=False)+'\n')
        staged.replace(output)
    return 1 if report['failed'] else 0


if __name__ == '__main__':
    sys.exit(main())
