"""Offline, immutable model-text projection; never invokes native toolchains."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from collections import Counter
import fcntl
import json
from pathlib import Path
import shutil
import sqlite3
import tempfile

from .common import SPLITS, changed, digest, dump, file_sha, roundtrip, write_json
from .minimal import IDENTITY, CONTENT

FIELDS = IDENTITY + CONTENT
TASKS = ('asm_to_patchir', 'patchir_to_c', 'asm_to_c', 'asm_and_patchir_to_c', 'asm_to_patchir_and_c')


def _paths(source):
    source = Path(source).resolve()
    if source.is_file():
        return {'train': source}
    paths = {s: source / (s + '.jsonl') for s in SPLITS if (source / (s + '.jsonl')).is_file()}
    if not paths:
        raise ValueError('no split JSONL files')
    return paths


def _validate(row):
    if not isinstance(row, dict) or set(row) != set(FIELDS):
        raise ValueError('expected exactly the minimal 16 fields')
    for key in FIELDS:
        if not isinstance(row[key], str) or not row[key].strip():
            raise ValueError('missing or invalid field: ' + key)
    for prefix in ('source_normalized', 'patchir'):
        roundtrip(row[prefix + '_diff'], row[prefix + '_before'], row[prefix + '_after'])


def _project(item):
    split, line, raw = item
    full=None
    try:
        from patchir.lite import project_pair
        row = json.loads(raw)
        _validate(row)
        full=dump(row)
        pair = project_pair(row['patchir_before'], row['patchir_after'])
        if not pair['projection_quality'].get('success'):
            raise ValueError('projection rejected: ' + str(pair['projection_quality'].get('errors', [])))
        lite = dict(row)
        for side in ('before', 'after', 'diff'):
            lite['patchir_' + side] = pair['patchir_lite_' + side]
        roundtrip(lite['patchir_diff'], lite['patchir_before'], lite['patchir_after'])
        return split, line, dump(row), dump(lite), dump(pair['projection_quality']), None
    except Exception as exc:
        return split, line, full, None, None, type(exc).__name__ + ': ' + str(exc)


def _task_pair(task, row):
    asm = [row['assembly_normalized_before'], row['assembly_normalized_after']]
    pir, c = row['patchir_diff'], row['source_normalized_diff']
    return {'asm_to_patchir': (asm, pir), 'patchir_to_c': (pir, c),
            'asm_to_c': (asm, c), 'asm_and_patchir_to_c': ([asm, pir], c),
            'asm_to_patchir_and_c': (asm, [pir, c])}[task]


def _eligibility(db):
    db.execute('DROP TABLE IF EXISTS tasks')
    db.execute('CREATE TABLE tasks (profile TEXT,task TEXT,split TEXT,line INTEGER,inp TEXT,label TEXT,reason TEXT)')
    for split, line, full, lite in db.execute('SELECT split,line,full,lite FROM rows WHERE full IS NOT NULL ORDER BY split,line'):
        for profile, payload in [('full', full), ('lite', lite)]:
            if payload is None:continue
            row = json.loads(payload)
            for task in TASKS:
                inp, label = _task_pair(task, row)
                reason = 'empty_patchir_diff' if task != 'asm_to_c' and not changed(row['patchir_diff']) else None
                db.execute('INSERT INTO tasks VALUES (?,?,?,?,?,?,?)', (profile, task, split, line, digest(inp), digest(label), reason))
    db.execute('CREATE INDEX task_groups ON tasks(profile,task,inp)')
    # Quarantine each task independently, including cross-split leakage.
    groups = db.execute('SELECT profile,task,inp,COUNT(DISTINCT label),COUNT(DISTINCT split) FROM tasks GROUP BY profile,task,inp').fetchall()
    for profile, task, inp, labels, splits in groups:
        reasons = []
        if labels > 1: reasons.append('same_input_conflicting_labels')
        if splits > 1: reasons.append('same_input_cross_split')
        if reasons:
            db.execute('UPDATE tasks SET reason=CASE WHEN reason IS NULL THEN ? ELSE reason||? END WHERE profile=? AND task=? AND inp=?',
                       (';'.join(reasons), ';' + ';'.join(reasons), profile, task, inp))
    db.commit()


def _publish(db, stage):
    counts = Counter()
    with ExitStack() as stack:
        streams = {s: stack.enter_context((stage / (s + '.jsonl')).open('w', encoding='utf-8')) for s in SPLITS}
        failures = stack.enter_context((stage / 'failures.jsonl').open('w', encoding='utf-8'))
        quality = stack.enter_context((stage / 'projection_quality.jsonl').open('w', encoding='utf-8'))
        for split, line, full, lite, q, error in db.execute('SELECT * FROM rows ORDER BY split,line'):
            if error:
                failures.write(dump({'split': split, 'line': line, 'reason': error}) + '\n'); counts['failed'] += 1
            else:
                streams[split].write(lite + '\n'); counts[split] += 1
                full_row, lite_row = json.loads(full), json.loads(lite)
                if not changed(lite_row['patchir_diff']):
                    counts['empty_lite_diff'] += 1
                    if changed(full_row['patchir_diff']): counts['full_change_removed_by_attributes'] += 1
                    if full_row['assembly_normalized_before'] != full_row['assembly_normalized_after']: counts['asm_visible_lite_empty'] += 1
                    if not changed(full_row['patchir_diff']): counts['full_and_lite_empty'] += 1
                quality.write(dump({'split': split, 'line': line, 'sample_id': json.loads(lite)['sample_id'], 'projection_quality': json.loads(q), 'empty_lite_diff': not changed(json.loads(lite)['patchir_diff'])}) + '\n')
    reports = {}
    # A parse failure belongs only to Lite tasks. Keep an independently gated
    # direct baseline from valid Full rows, including unsupported Lite syntax.
    direct=stage/'direct'/'asm_to_c';direct.mkdir(parents=True)
    direct_counts=Counter();seen=set()
    with ExitStack() as stack:
        streams={s:stack.enter_context((direct/(s+'.jsonl')).open('w',encoding='utf-8')) for s in SPLITS}
        for split,line,payload,inp,label in db.execute('SELECT r.split,r.line,r.full,t.inp,t.label FROM rows r JOIN tasks t ON r.split=t.split AND r.line=t.line WHERE t.profile=? AND t.task=? AND t.reason IS NULL ORDER BY r.split,r.line', ('full','asm_to_c')):
            if (inp,label) in seen:continue
            seen.add((inp,label));streams[split].write(payload+'\n');direct_counts[split]+=1
    write_json(direct/'manifest.json',{'patchir_profile':'full','task':'asm_to_c','variants':dict(direct_counts),'note':'independent of Lite projection success','files':{s+'.jsonl':file_sha(direct/(s+'.jsonl')) for s in SPLITS}})
    common_sets = []
    for task in TASKS:
        eligible = set()
        reasons = Counter()
        details = []
        for profile, split, line, reason in db.execute('SELECT profile,split,line,reason FROM tasks WHERE task=?', (task,)):
            if reason:
                reasons[profile + ':' + reason] += 1
                details.append({'profile': profile, 'split': split, 'line': line, 'reason': reason})
        # Same representatives, unique actual input+label within EACH profile.
        seen_full, seen_lite = set(), set()
        for split, line, fi, fl, li, ll in db.execute('SELECT f.split,f.line,f.inp,f.label,l.inp,l.label FROM tasks f JOIN tasks l ON f.task=l.task AND f.split=l.split AND f.line=l.line WHERE f.profile="full" AND l.profile="lite" AND f.task=? AND f.reason IS NULL AND l.reason IS NULL ORDER BY f.split,f.line', (task,)):
            fk,lk=(fi,fl),(li,ll)
            if fk not in seen_full and lk not in seen_lite:
                seen_full.add(fk);seen_lite.add(lk);eligible.add((split,line))
        common_sets.append(eligible)
        reports[task] = {'common_eligible_rows': len(eligible), 'reasons': dict(reasons), 'quarantine': details}
        _write_common(db, stage / 'common' / task, eligible)
    intersection = set.intersection(*common_sets) if common_sets else set()
    _write_common(db, stage / 'common' / 'all_tasks', intersection)
    write_json(stage / 'task_quality.json', reports)
    return counts, reports, len(intersection)


def _write_common(db, destination, eligible):
    for profile in ('full', 'lite'):
        root = destination / profile
        root.mkdir(parents=True)
        with ExitStack() as stack:
            streams = {s: stack.enter_context((root / (s + '.jsonl')).open('w', encoding='utf-8')) for s in SPLITS}
            counts = Counter()
            for split, line, payload in db.execute('SELECT split,line,' + profile + ' FROM rows WHERE error IS NULL ORDER BY split,line'):
                if (split, line) in eligible:
                    streams[split].write(payload + '\n'); counts[split] += 1
        write_json(root / 'manifest.json', {'patchir_profile': profile, 'cohort': 'paired_common', 'variants': {s: counts[s] for s in SPLITS}, 'files': {s + '.jsonl': file_sha(root / (s + '.jsonl')) for s in SPLITS}})


def project_dataset(input, output, profile='lite', jobs=1, batch_size=128, progress=True, resume=False, work_root=None):
    from patchir import lite as rules
    if profile != 'lite': raise ValueError('offline projection requires profile=lite')
    if jobs < 1 or batch_size < 1: raise ValueError('jobs and batch_size must be positive')
    source, output = Path(input).resolve(), Path(output).resolve()
    if source == output or source in output.parents or output in source.parents:
        raise ValueError('output must be separate from immutable input')
    if output.exists(): raise FileExistsError(output)
    paths = _paths(source)
    upstream = json.loads((source / 'manifest.json').read_text()) if source.is_dir() and (source / 'manifest.json').exists() else {}
    if upstream.get('view')=='native' or upstream.get('provenance',{}).get('view')=='native':
        raise ValueError('PatchIR-Lite requires model-text input, not native view')
    frozen = {'inputs': {s: {'path': str(p), 'sha256': file_sha(p)} for s, p in paths.items()},
              'code': file_sha(__file__), 'rules': file_sha(rules.__file__),
              'diff_code': file_sha(Path(rules.__file__).with_name('minimal_diff.py')),
              'source_manifest_sha256': file_sha(source / 'manifest.json') if source.is_dir() and (source / 'manifest.json').exists() else None,
              'output': str(output), 'profile': profile}
    work = Path(work_root).resolve() if work_root else output.with_name(output.name + '.projection-work')
    if work == source or source in work.parents or work == output or output in work.parents:
        raise ValueError('work directory must be separate from input and output')
    work.mkdir(parents=True, exist_ok=True)
    with (work / 'lock').open('a') as lock:
        try: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError: raise RuntimeError('projection already running') from None
        with sqlite3.connect(work / 'journal.sqlite') as db:
            db.execute('CREATE TABLE IF NOT EXISTS metadata (identity TEXT)')
            previous = db.execute('SELECT identity FROM metadata').fetchone()
            if previous:
                if not resume: raise ValueError('work exists; use resume=True')
                if previous[0] != dump(frozen): raise ValueError('resume identity mismatch: input/code/rules changed')
            else:
                db.execute('INSERT INTO metadata VALUES (?)', (dump(frozen),))
            db.execute('CREATE TABLE IF NOT EXISTS rows (split TEXT,line INTEGER,full TEXT,lite TEXT,quality TEXT,error TEXT,PRIMARY KEY(split,line))')
            db.commit()
            total = 0
            for path in paths.values():
                with path.open(encoding='utf-8') as stream:
                    total += sum(1 for line in stream if line.strip())
            from rich.progress import Progress
            with Progress(disable=not progress) as bar, ThreadPoolExecutor(max_workers=jobs) as pool:
                task = bar.add_task('Project PatchIR-Lite', total=total)
                batch = []
                def flush():
                    for result in pool.map(_project, batch):
                        db.execute('INSERT OR REPLACE INTO rows VALUES (?,?,?,?,?,?)', result)
                        bar.advance(task)
                    db.commit(); batch.clear()
                for split, path in paths.items():
                    with path.open(encoding='utf-8') as stream:
                        for line, raw in enumerate(stream, 1):
                            if not raw.strip(): continue
                            if db.execute('SELECT 1 FROM rows WHERE split=? AND line=?', (split, line)).fetchone():
                                bar.advance(task); continue
                            batch.append((split, line, raw))
                            if len(batch) >= batch_size: flush()
                if batch: flush()
            if frozen['inputs'] != {s: {'path': str(p), 'sha256': file_sha(p)} for s, p in _paths(source).items()}:
                raise ValueError('input changed during projection')
            if frozen['code'] != file_sha(__file__) or frozen['rules'] != file_sha(rules.__file__) or frozen['diff_code'] != file_sha(Path(rules.__file__).with_name('minimal_diff.py')):
                raise ValueError('projection code or rules changed during conversion')
            current_manifest = file_sha(source / 'manifest.json') if source.is_dir() and (source / 'manifest.json').exists() else None
            if frozen['source_manifest_sha256'] != current_manifest:
                raise ValueError('source manifest changed during conversion')
            _eligibility(db)
            output.parent.mkdir(parents=True, exist_ok=True)
            stage = Path(tempfile.mkdtemp(prefix=output.name + '.tmp-', dir=output.parent))
            try:
                counts, reports, common_count = _publish(db, stage)
                manifest = {'version': 'patchdec-training-minimal-v2', 'fields': list(FIELDS),
                    'patchir_profile': 'lite', 'patchir_profile_version': rules.PROFILE_VERSION,
                    'projection_rule_version': rules.PROJECTION_RULE_VERSION,
                    'removed_attribute_types': list(rules.REMOVED_ATTRIBUTES),
                    'source_dataset_version': upstream.get('version', 'unknown'),
                    'provenance': upstream.get('provenance', {}),
                    'stable_sample_identity': 'inherited unchanged from input sample_id',
                    'split_seed': upstream.get('split_seed', 'unknown; inherited splits, not reassigned'),
                    'variants': {s: counts[s] for s in SPLITS}, 'projection_failures': counts['failed'],
                    'paired_common_rows': common_count,
                    'direct_baseline': 'direct/asm_to_c (Full evidence; independent of Lite projection success)',
                    'observability': {k: counts[k] for k in ('empty_lite_diff','full_change_removed_by_attributes','asm_visible_lite_empty','full_and_lite_empty')},
                    'task_reports': {t: {k:v for k,v in r.items() if k != 'quarantine'} for t,r in reports.items()},
                    'frozen_identity': frozen, 'patchir_projection_executable': False,
                    'validation_scope': 'model projection consistency; not LLVM verifier',
                    'files': {s + '.jsonl': file_sha(stage / (s + '.jsonl')) for s in SPLITS}}
                write_json(stage / 'manifest.json', manifest)
                audit = audit_projected_dataset(stage, source)
                if audit['issues']: raise ValueError('projection audit failed: ' + str(audit['issues'][:3]))
                write_json(stage / 'audit.json', audit)
                stage.rename(output)
                return manifest
            finally:
                if stage.exists(): shutil.rmtree(stage)


def audit_projected_dataset(input, full_input=None):
    from patchir.lite import project_pair
    from patchir.minimal_diff import minimal_diff
    root = Path(input)
    manifest = json.loads((root / 'manifest.json').read_text())
    issues, counts, ids = [], Counter(), set()
    # Disk-backed references keep source comparison bounded in memory.
    with tempfile.TemporaryDirectory(prefix='patchir-audit-') as temporary, sqlite3.connect(Path(temporary) / 'refs.sqlite') as refs:
        refs.execute('CREATE TABLE refs (sid TEXT PRIMARY KEY,split TEXT,payload TEXT)')
        if full_input:
            for split, path in _paths(full_input).items():
                for line in path.open(encoding='utf-8'):
                    try:
                        row = json.loads(line); _validate(row)
                        refs.execute('INSERT INTO refs VALUES (?,?,?)', (row['sample_id'], split, dump(row)))
                    except (ValueError, KeyError, TypeError): continue
        for split, path in _paths(root).items():
            if manifest.get('files', {}).get(path.name) != file_sha(path): issues.append({'split': split, 'error': 'file hash mismatch'})
            for n, line in enumerate(path.open(encoding='utf-8'), 1):
                try:
                    row = json.loads(line)
                    if set(row) != set(FIELDS): raise ValueError('unexpected fields')
                    if any(not isinstance(row[k], str) or not row[k].strip() for k in FIELDS if k != 'patchir_diff'): raise ValueError('invalid field')
                    if row['sample_id'] in ids: raise ValueError('duplicate sample_id')
                    ids.add(row['sample_id'])
                    for prefix in ('source_normalized', 'patchir'):
                        roundtrip(row[prefix + '_diff'], row[prefix + '_before'], row[prefix + '_after'])
                    if minimal_diff(row['patchir_before'], row['patchir_after']) != row['patchir_diff']: raise ValueError('nonminimal or noncanonical PatchIR diff')
                    pair = project_pair(row['patchir_before'], row['patchir_after'])
                    if not pair['projection_quality'].get('success'): raise ValueError('projection consistency failed')
                    if any(pair['patchir_lite_' + s] != row['patchir_' + s] for s in ('before', 'after', 'diff')): raise ValueError('Lite idempotence failed')
                    if full_input:
                        ref = refs.execute('SELECT split,payload FROM refs WHERE sid=?', (row['sample_id'],)).fetchone()
                        if not ref or ref[0] != split: raise ValueError('source identity/split missing')
                        full = json.loads(ref[1]); expected = project_pair(full['patchir_before'], full['patchir_after'])
                        if any(full[k] != row[k] for k in FIELDS if not k.startswith('patchir_')): raise ValueError('non-PatchIR field changed')
                        if any(expected['patchir_lite_' + s] != row['patchir_' + s] for s in ('before', 'after', 'diff')): raise ValueError('source projection mismatch')
                    counts[split] += 1
                    if not changed(row['patchir_diff']): counts['empty_lite_diff'] += 1
                except Exception as exc: issues.append({'split': split, 'line': n, 'error': str(exc)})
            if counts[split] != manifest.get('variants', {}).get(split, 0): issues.append({'split': split, 'error': 'row count mismatch'})
    return {'issues': issues, 'counts': dict(counts), 'validation_scope': 'model projection consistency; not LLVM verifier', 'source_projection_checked': bool(full_input)}
