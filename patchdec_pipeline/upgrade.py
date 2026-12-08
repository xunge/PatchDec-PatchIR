"""Upgrade captured Clang 18 workspaces without compiling historical sources."""
import argparse
import json
import sqlite3
import tempfile
import subprocess
import re
import fcntl
from collections import Counter
from pathlib import Path
from . import common
from .augment import augment
from .store import connect, create, report
from .merge import merge_caches
from .minimal import publish_minimal, audit_minimal


def migration_code_digest(root=None):
    """Fingerprint every Python component that can affect upgraded artifacts."""
    root=Path(root) if root is not None else Path(__file__).resolve().parents[1]
    directories=('patchdec_pipeline','patchdec_assembly','scripts/patchdec_v323','patchir')
    files=sorted({path for directory in directories for path in (root/directory).rglob('*.py')
                  if path.is_file() and '__pycache__' not in path.parts})
    return common.digest([(str(path.relative_to(root)),common.file_sha(path)) for path in files])


def readonly(path):
    return sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro', uri=True)


def reusable_patchir(old_row, row, result, prior_config, config):
    """Reuse only a verified result for the same source identities and IR bytes."""
    if prior_config.get('plugin_sha256') != config['plugin_sha256']:
        raise ValueError('cached PatchIR plugin hash differs')
    if prior_config.get('view') != config['view'] or prior_config.get('raw') != config['raw']:
        raise ValueError('cached PatchIR presentation differs')
    keys=('function_name','function_symbol_mapping','identifier_mapping','source_canonical_before',
          'source_canonical_after','source_canonical_diff')
    if any(old_row.get(k)!=row.get(k) for k in keys):
        raise ValueError('cached source or function identities differ')
    q=result['patchir_quality']
    if q.get('function')!=row['function_name'] or not q.get('original_modules_verified') or not q.get('native_full_modules_verified'):
        raise ValueError('cached PatchIR lacks verified complete modules')
    if q.get('engine_llvm_major')!=18 or q.get('flags') or not q.get('eligible'):
        raise ValueError('cached PatchIR quality gate failed')
    for side in common.SIDES:
        expected=row['normalization_context_used'][side]['ir_sha256']
        if old_row['normalization_context_used'][side]['ir_sha256']!=expected or q['input_modules'][side]['sha256']!=expected:
            raise ValueError('cached PatchIR IR hash differs')
        mapping=result['patchir_symbol_mapping'][side]
        if any(mapping.get(name)!=alias for name,alias in row['function_symbol_mapping'].items()):
            raise ValueError('cached PatchIR symbol mapping differs')
        for item in row['identifier_mapping'][side]['context_aliases']:
            if item['kind'] in ('func','global') and mapping.get(item['original'])!=item['normalized']:
                raise ValueError('cached PatchIR source aliases differ')
    common.roundtrip(result['patchir_diff'],result['patchir_before'],result['patchir_after'])
    if not common.changed(result['patchir_diff']):raise ValueError('empty cached PatchIR patch')
    return result


def discover(root):
    root=Path(root).resolve()
    if (root/'normalized/manifest.json').is_file():return [root]
    batches=sorted(p.parent for p in root.glob('batch-*/normalized'))
    if not batches:raise ValueError('no batch-*/normalized directories in '+str(root))
    return batches


def source_gate(row):
    q=row['normalization_quality']
    if q.get('ast_binding_validation')!='passed' or any(q.get('canonical_validation',{}).get(s)!='whole_module_ir_equal' for s in common.SIDES):
        raise ValueError('source normalization was not verified against complete modules')
    for prefix in ('source_canonical','llvm_ir_normalized'):
        common.roundtrip(row[prefix+'_diff'],row[prefix+'_before'],row[prefix+'_after'])
    if not common.changed(row['source_canonical_diff']):raise ValueError('empty source patch')


def candidates(batch, include_quarantine=False):
    seen={}
    for split in common.SPLITS:
        path=batch/'normalized'/(split+'.jsonl')
        with path.open() as stream:
            for line in stream:
                if line.strip():
                    row=json.loads(line); row['split']=split
                    sid=row['sample_id']
                    if sid in seen and seen[sid]!=row:raise ValueError('conflicting old sample_id: '+sid)
                    if sid not in seen:seen[sid]=row;yield row
    if include_quarantine:
        path=batch/'normalized/quarantine.jsonl'
        if path.is_file():
            with path.open() as stream:
                for line in stream:
                    if not line.strip():continue
                    row=json.loads(line)
                    if 'normalization_context_used' not in row:continue
                    if row.get('split') not in common.SPLITS:continue
                    if row['sample_id'] not in seen:seen[row['sample_id']]=row;yield row


def publish_upgrade(db, out, provenance, resume=False):
    out=Path(out).resolve()
    if not out.exists():return publish_minimal(db,out,provenance)
    if not resume:raise FileExistsError(out)
    with tempfile.TemporaryDirectory(prefix='upgrade-export-',dir=out.parent) as tmp:
        manifest=publish_minimal(db,Path(tmp)/'dataset',provenance)
        previous=json.loads((out/'manifest.json').read_text())
        if previous.get('files')!=manifest['files'] or previous.get('provenance')!=provenance:
            raise ValueError('existing output differs from resumed migration; choose a new --out')
        if audit_minimal(out)['issues']:raise ValueError('existing output audit failed')
        return previous


def upgrade(a):
    work=Path(a.work_root).resolve();old=Path(a.old_work_root).resolve();out=Path(a.out).resolve()
    if old==work or old in work.parents or old==out or old in out.parents:
        raise ValueError('new work root and output must be outside the old workspace')
    work.mkdir(parents=True,exist_ok=True)
    with (work/'upgrade.lock').open('a') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise ValueError('another migration owns this work root')
        return _upgrade_locked(a)


def _upgrade_locked(a):
    from .assembly_upgrade import reextract_row
    refreshing=getattr(a,'command','upgrade')=='refresh'
    prefix='refresh' if refreshing else 'upgrade'
    if refreshing:
        from .refresh import prepare_row, compute_patchir, regression, REFRESH_PROTOCOL, source_diff_identity, reuse_patchir_for_source_diff
    def prepare(row):
        options=dict(assembly_format=a.assembly_format,assembly_data_mode=a.assembly_data_mode,
                     opt=a.opt,objdump=a.objdump,timeout=a.timeout,max_module_mb=a.max_module_mb)
        return prepare_row(row,source_diff_mode=a.source_diff_mode,**options) if refreshing else reextract_row(row,**options)
    old=Path(a.old_work_root).resolve(); work=Path(a.work_root).resolve()
    out=Path(a.out).resolve()
    if old==work or old in work.parents or old==out or old in out.parents:
        raise ValueError('new work root and output must be outside the old workspace')
    work.mkdir(parents=True,exist_ok=True)
    plugin=Path(a.plugin).resolve()
    from patchir.toolchain import Toolchain
    Toolchain(plugin,a.opt,a.timeout).check()
    versions={}
    for name,tool in (('opt',a.opt),('objdump',a.objdump)):
        run=subprocess.run([tool,'--version'],capture_output=True,text=True,timeout=a.timeout,check=True)
        if not re.search(r'(?:LLVM|llvm|version)[^\n]*\b18\.',run.stdout+run.stderr):
            raise ValueError(name+' must be LLVM 18')
        versions[name]=run.stdout+run.stderr
    config={'plugin':str(plugin),'plugin_sha256':common.file_sha(plugin),'opt':a.opt,'timeout':a.timeout,
            'max_module_mb':a.max_module_mb,'raw':False,'view':'model','unit_root':str(old),
            'unit_maps':[],'scratch':None,'audit_dir':None,
            'assembly_format':a.assembly_format,'assembly_data_mode':a.assembly_data_mode,
            'migration_protocol':common.VERSION,'tool_versions':versions,
            'code_sha256':migration_code_digest()}
    if refreshing:
        config.update(refresh_protocol=REFRESH_PROTOCOL,source_diff_mode=a.source_diff_mode,
            patchir_policy=getattr(a,'patchir_policy','recompute'),
            recompute_functions=sorted(set(filter(None,getattr(a,'recompute_functions','').split(',')))),**source_diff_identity())
    inputs=[]; caches=[]; totals=Counter();patches=set()
    for batch in discover(old):
        target=work/batch.name;target.mkdir(exist_ok=True)
        journal_path=target/(prefix+'.sqlite')
        if journal_path.exists() and not a.resume:raise FileExistsError('migration exists; use --resume')
        journal=connect(journal_path)
        prior=None
        try:
            journal.executescript('CREATE TABLE IF NOT EXISTS state(sid TEXT PRIMARY KEY,signature TEXT,status TEXT,payload TEXT,result TEXT,error TEXT); CREATE TABLE IF NOT EXISTS config(value TEXT); CREATE TABLE IF NOT EXISTS stages(sid TEXT,stage TEXT,PRIMARY KEY(sid,stage)); CREATE TABLE IF NOT EXISTS regressions(sid TEXT PRIMARY KEY,payload TEXT);')
            signature=common.dump({'config':config,'old':str(batch),'include_quarantine':a.include_quarantine,'limit':a.limit,'require_cached_patchir':getattr(a,'require_cached_patchir',False),
                **({'old_files':[(str(p),common.file_sha(p)) for p in sorted((batch/'normalized').glob('*.json*'))]} if refreshing else {})})
            previous=journal.execute('SELECT value FROM config').fetchone()
            if previous and previous[0]!=signature:raise ValueError('migration configuration changed; use a new work root')
            if not previous:
                with journal:journal.execute('INSERT INTO config VALUES(?)',(signature,))
            prior=readonly(batch/'patchir.sqlite') if (batch/'patchir.sqlite').is_file() else None
            prior_spec=json.loads(prior.execute("SELECT value FROM meta WHERE key='spec'").fetchone()[0]) if prior else {}
            prior_cfg=prior_spec.get('config',{})
            for raw,split,count,expected in prior_spec.get('files',[]):
                path=Path(raw).resolve()
                if path in [(batch/'normalized'/(s+'.jsonl')).resolve() for s in common.SPLITS] and common.file_sha(path)!=expected:
                    raise ValueError('old normalized input hash mismatch: '+str(path))
            rows=candidates(batch,a.include_quarantine)
            if refreshing:
                try:
                    from rich.progress import track
                    import sys
                    rows=track(rows,description='Refresh '+batch.name,disable=not sys.stderr.isatty())
                except ImportError:pass
            for index,row in enumerate(rows):
                if a.limit and index>=a.limit:break
                totals['raw_patches']+=1;patches.add((row['project'],row['patch_id']));sid=row['sample_id']; row_signature=common.digest(row)
                entry=journal.execute('SELECT signature,status FROM state WHERE sid=?',(sid,)).fetchone()
                if entry and entry[0]!=row_signature:raise ValueError('old row changed: '+sid)
                if entry and entry[1]=='ok':
                    # Recheck real artifacts even when JSON and the journal are unchanged.
                    source_gate(row)
                    checked=prepare(row)
                    common.validate_row(checked,checked['split'])
                    stored=journal.execute('SELECT payload FROM state WHERE sid=?',(sid,)).fetchone()[0]
                    if common.dump(checked)!=stored:raise ValueError('revalidated artifacts changed: '+sid)
                    continue
                if entry and not a.retry_failed:continue
                try:
                    source_gate(row)
                    with journal:journal.execute('INSERT OR IGNORE INTO stages VALUES(?,?)',(sid,'source_normalization_success'))
                    upgraded=prepare(row)
                    with journal:
                        for stage in ('compilation_artifact_verified','assembly_processing_success'):
                            journal.execute('INSERT OR IGNORE INTO stages VALUES(?,?)',(sid,stage))
                    if refreshing:
                        with journal:
                            for stage in ('source_diff_recomputed','immutable_text_verified'):
                                journal.execute('INSERT OR IGNORE INTO stages VALUES(?,?)',(sid,stage))
                    common.validate_row(upgraded,upgraded['split'])
                    cached=prior.execute('SELECT payload,result,status FROM rows WHERE sid=?',(sid,)).fetchone() if prior else None
                    result=None
                    if not refreshing and cached and cached[2]=='ok' and cached[1]:
                        try:result=reusable_patchir(json.loads(cached[0]),upgraded,json.loads(cached[1]),prior_cfg,config)
                        except (ValueError,KeyError,TypeError):pass
                    if refreshing and config['patchir_policy']!='recompute':
                        forced=config['patchir_policy']=='affected' and upgraded['function_name'] in config['recompute_functions']
                        if not forced and cached and cached[2]=='ok' and cached[1]:
                            try:result=reuse_patchir_for_source_diff(json.loads(cached[0]),upgraded,json.loads(cached[1]),prior_cfg,config)
                            except (ValueError,KeyError,TypeError):pass
                        if not forced and result is None and config['patchir_policy']=='reuse':
                            raise ValueError('no valid cached PatchIR for diff-only reuse')
                    if result is None:
                        if getattr(a,'require_cached_patchir',False):raise ValueError('no valid cached PatchIR; strict cache reuse requested')
                        result=compute_patchir(upgraded,config) if refreshing else augment(upgraded,config)
                        with journal:journal.execute('INSERT OR IGNORE INTO stages VALUES(?,?)',(sid,'patchir_recomputed'))
                    else:
                        with journal:journal.execute('INSERT OR IGNORE INTO stages VALUES(?,?)',(sid,'patchir_reused'))
                    with journal:journal.execute('INSERT OR IGNORE INTO stages VALUES(?,?)',(sid,'patchir_success'))
                    if refreshing:
                        from .visibility import visibility
                        result['input_observability']=visibility(upgraded,result)
                        previous_result=json.loads(cached[1]) if cached and cached[1] else None
                        with journal:journal.execute('INSERT OR REPLACE INTO regressions VALUES(?,?)',
                            (sid,common.dump(regression(row,upgraded,result,previous_result))))
                    status='ok';error=None;payload=common.dump(upgraded);result=common.dump(result)
                except Exception as exc:
                    status='failed';error=type(exc).__name__+': '+str(exc);payload=result=None
                with journal:journal.execute('INSERT OR REPLACE INTO state VALUES(?,?,?,?,?,?)',(sid,row_signature,status,payload,result,error))
            normalized=target/'normalized';normalized.mkdir(exist_ok=True);counts=Counter()
            for split in common.SPLITS:
                with (normalized/(split+'.jsonl')).open('w') as stream:
                    for payload, in journal.execute("SELECT payload FROM state WHERE status='ok' ORDER BY sid"):
                        row=json.loads(payload)
                        if row['split']==split:stream.write(payload+'\n');counts[split]+=1
            common.write_json(normalized/'manifest.json',{'version':common.VERSION,'include_uncertain':False,'variants':dict(counts)})
            failures=[{'sample_id':sid,'error':error} for sid,error in journal.execute("SELECT sid,error FROM state WHERE status='failed' ORDER BY sid")]
            common.write_json(target/(prefix+'-failures.json'),failures)
            if refreshing:
                common.write_json(target/'refresh-regression.json',[json.loads(payload) for payload, in journal.execute('SELECT payload FROM regressions ORDER BY sid')])
            # Regenerating the inexpensive index is safe; the journal owns resumability.
            cache=target/'patchir.sqlite'
            for suffix in ('','-wal','-shm'):Path(str(cache)+suffix).unlink(missing_ok=True)
            db=create(cache,[normalized],config)
            try:
                with db:
                    for sid,result in journal.execute("SELECT sid,result FROM state WHERE status='ok'"):
                        db.execute("UPDATE rows SET status='ok',result=? WHERE sid=? AND status='pending'",(result,sid))
                stages=dict(journal.execute('SELECT stage,COUNT(*) FROM stages GROUP BY stage'))
                common.write_json(target/(prefix+'-report.json'),{'index':report(db),'failures':len(failures),'stages':stages})
                totals.update(stages)
            finally:db.close()
            inputs.append(str(normalized));caches.append(str(cache));totals['failed']+=len(failures)
            totals['assembly_and_source_verified']+=sum(counts.values())
            totals['data_references_resolved']+=sum(json.loads(payload)['normalization_quality'].get('binary_resolved_data_refs',0) for payload, in journal.execute("SELECT payload FROM state WHERE status='ok'"))
        finally:
            journal.close()
            if prior:prior.close()
    merged=work/'merged.sqlite'
    for suffix in ('','-wal','-shm'):Path(str(merged)+suffix).unlink(missing_ok=True)
    db=merge_caches(merged,inputs,caches)
    try:
        result=publish_upgrade(db,a.out,{'migration_from':str(old),'no_historical_compilation':True,**({'refresh_protocol':REFRESH_PROTOCOL,'source_diff_mode':a.source_diff_mode} if refreshing else {})},a.resume)
        totals['final_training_samples']=sum(result['variants'].values())
        totals['label_conflicts']=db.execute("SELECT COUNT(DISTINCT sid) FROM (SELECT sid FROM blocks WHERE reason LIKE '%conflict%' UNION SELECT sid FROM ir_blocks WHERE reason LIKE '%conflict%')").fetchone()[0]
    finally:db.close()
    totals['unique_patches']=len(patches)
    common.write_json(work/(prefix+'-report.json'),dict(totals));return dict(totals)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    s=sub.add_parser('upgrade');s.add_argument('--old-work-root',required=True);s.add_argument('--work-root',required=True);s.add_argument('--out',required=True)
    s.add_argument('--plugin',default=str(Path(__file__).resolve().parents[1]/'build/PatchIR.so'));s.add_argument('--opt',default='opt-18');s.add_argument('--objdump',default='llvm-objdump-18')
    s.add_argument('--assembly-format',choices=('compact','addressed'),default='compact');s.add_argument('--assembly-data-mode',choices=('none','referenced-constants'),default='referenced-constants')
    s.add_argument('--timeout',type=int,default=300);s.add_argument('--max-module-mb',type=int,default=64);s.add_argument('--limit',type=int,default=0)
    s.add_argument('--include-quarantine',action=argparse.BooleanOptionalAction,default=True)
    for flag in ('resume','retry-failed','require-cached-patchir'):s.add_argument('--'+flag,action='store_true')
    refresh_parser=sub.add_parser('refresh',help='recompute source diff and PatchIR from immutable saved Clang18 artifacts')
    for action in sub.choices['upgrade']._actions:
        if action.dest not in ('help','require_cached_patchir'):
            refresh_parser._add_action(action)
    refresh_parser.add_argument('--source-diff-mode',choices=('ast','line'),default='ast')
    refresh_parser.add_argument('--patchir-policy',choices=('recompute','reuse','affected'),default='recompute')
    refresh_parser.add_argument('--recompute-functions',default='',help='comma-separated function names for affected policy')
    s=sub.add_parser('stats');s.add_argument('--cache',required=True)
    s=sub.add_parser('audit');s.add_argument('--input',required=True);s.add_argument('--report')
    s.add_argument('--verify-native',action='store_true');s.add_argument('--cache');s.add_argument('--opt',default='opt-18');s.add_argument('--objdump',default='llvm-objdump-18')
    s=sub.add_parser('merge');s.add_argument('--inputs',nargs='+',required=True);s.add_argument('--caches',nargs='+',required=True);s.add_argument('--cache',required=True);s.add_argument('--out',required=True);s.add_argument('--resume',action='store_true')
    a=p.parse_args(argv)
    if a.command in ('upgrade','refresh'):
        if a.command=='refresh' and a.patchir_policy=='affected' and not a.recompute_functions.strip():p.error('affected requires --recompute-functions')
        if a.timeout<1 or a.max_module_mb<1 or a.limit<0:p.error('invalid resource limit')
        result=upgrade(a)
    elif a.command=='audit':
        result=audit_minimal(a.input,verify_native=a.verify_native,cache=a.cache,opt=a.opt,objdump=a.objdump)
        if a.report:common.write_json(a.report,result)
    else:
        db=merge_caches(a.cache,a.inputs,a.caches,a.resume) if a.command=='merge' else readonly(a.cache)
        try:result=publish_minimal(db,a.out) if a.command=='merge' else report(db)
        finally:db.close()
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return int(bool(result.get('issues')))

def cli():
    from patchir.errors import PatchIRError
    try:return main()
    except (ValueError,OSError,subprocess.SubprocessError,sqlite3.Error,PatchIRError) as exc:
        import sys
        print(type(exc).__name__+': '+str(exc),file=sys.stderr)
        return 1


if __name__=='__main__':raise SystemExit(cli())
