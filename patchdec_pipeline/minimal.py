"""Publish only strict common training records, with paired source/ASM/PatchIR."""
from collections import Counter, defaultdict
from contextlib import ExitStack
import json
from pathlib import Path
import shutil
import tempfile
from .common import SPLITS, changed, digest, file_sha, roundtrip, write_json
from .export import prepare_cohort
from .store import report
from .progress import emit

IDENTITY=('sample_id','project','patch_id','optimization')
CONTENT=('source_before','source_after','source_normalized_before','source_normalized_after',
         'source_normalized_diff','assembly_raw_before','assembly_raw_after',
         'assembly_normalized_before','assembly_normalized_after',
         'patchir_before','patchir_after','patchir_diff')


def training_row(row):
    # Use the SAME canonical C label used by the existing common-cohort conflict checks.
    out={k:row[k] for k in IDENTITY}
    for key in CONTENT:
        src=key.replace('source_normalized','source_canonical')
        value=row.get(src)
        if not isinstance(value,str) or not value.strip():
            raise ValueError('missing training field: '+src)
        out[key]=value
    for prefix in ('source_normalized','patchir'):
        roundtrip(out[prefix+'_diff'],out[prefix+'_before'],out[prefix+'_after'])
    return out


def publish_minimal(db, out, provenance=None, patchir_profile=None):
    spec=db.execute("SELECT value FROM meta WHERE key='spec'").fetchone()
    cfg=json.loads(spec[0]).get('config',{}) if spec else {}
    profile=patchir_profile or cfg.get('patchir_profile','full')
    if profile not in ('full','lite'):raise ValueError('unknown PatchIR profile')
    if profile=='full':return _publish_full(db,out,provenance)
    if cfg.get('view','model')!='model':raise ValueError('PatchIR-Lite requires --view model')
    out=Path(out).resolve()
    if out.exists():raise FileExistsError(out)
    full=out.with_name(out.name+'.full')
    if not full.exists():_publish_full(db,full,provenance)
    else:
        # Only resume a Full archive from this exact cache and provenance.
        manifest=json.loads((full/'manifest.json').read_text())
        if manifest.get('audit_cache')!=db.execute('PRAGMA database_list').fetchone()[2] or manifest.get('provenance')!=(provenance or {}):
            raise ValueError('existing Full archive differs from publication source')
        if audit_minimal(full)['issues']:raise ValueError('existing Full archive failed audit')
    from .project_dataset import project_dataset
    return project_dataset(full,out,resume=out.with_name(out.name+'.projection-work').exists())


def _publish_full(db, out, provenance=None):
    if db.execute("SELECT COUNT(*) FROM rows WHERE selected=1 AND status='pending'").fetchone()[0]:
        raise ValueError('augmentation incomplete')
    out=Path(out).resolve()
    if out.exists():
        raise FileExistsError(out)
    out.parent.mkdir(parents=True,exist_ok=True)
    prepare_cohort(db)
    stage=Path(tempfile.mkdtemp(prefix=out.name+'.tmp-',dir=out.parent))
    counts=Counter(); rejected=Counter(); processed=0
    total=db.execute('SELECT COUNT(*) FROM rows').fetchone()[0]
    try:
        with ExitStack() as stack:
            streams={s:stack.enter_context((stage/(s+'.jsonl')).open('w',encoding='utf-8')) for s in SPLITS}
            emit('export',0,total)
            for sid,split,payload,status,result in db.execute('SELECT sid,split,payload,status,result FROM rows ORDER BY split,sid'):
                processed+=1
                if status!='ok':
                    rejected[status]+=1
                elif db.execute('SELECT 1 FROM ir_blocks WHERE sid=? LIMIT 1',(sid,)).fetchone():
                    rejected['ir_quality_or_task_conflict']+=1
                else:
                    row=json.loads(payload); row.update(json.loads(result))
                    streams[split].write(json.dumps(training_row(row),ensure_ascii=False)+'\n')
                    counts[split]+=1
                emit('export',processed,total)
        if not sum(counts.values()):
            raise ValueError('no eligible common training samples; inspect batch reports and global index')
        manifest={'version':'patchdec-training-minimal-v2','variants':{s:counts[s] for s in SPLITS},
                  'patchir_profile':'full','patchir_profile_version':'1.0',
                  'projection_rule_version':None,'removed_attribute_types':[],
                  'source_dataset_version':'patchdec-training-minimal-v2',
                  'stable_sample_identity':'inherited unchanged from sample_id',
                  'split_seed':None,
                  'fields':list(IDENTITY+CONTENT),'cohort':'common','compiler_major':18,
                  'source_normalization':'existing V3.2.3 canonical normalization; not variables-only',
                  'assembly_raw':'verified Intel projection with original function symbols; referenced ELF constants optional',
                  'patchir_projection_executable':False,
                  'files':{s+'.jsonl':file_sha(stage/(s+'.jsonl')) for s in SPLITS},
                  'rejected':dict(rejected),'index':report(db),
                  'ir_quarantine_reasons':dict(db.execute('SELECT reason,COUNT(*) FROM ir_blocks GROUP BY reason')),
                  'audit_cache':db.execute('PRAGMA database_list').fetchone()[2],
                  'provenance':provenance or {}}
        write_json(stage/'manifest.json',manifest)
        checked=audit_minimal(stage)
        if checked['issues']:
            raise ValueError('minimal audit failed: '+str(checked['issues'][:5]))
        stage.rename(out)
        return manifest
    finally:
        if stage.exists():shutil.rmtree(stage)


def audit_minimal(root, verify_native=False, cache=None, opt='opt-18', objdump='llvm-objdump-18'):
    root=Path(root); manifest=json.loads((root/'manifest.json').read_text())
    counts=Counter(); issues=[]; ids=set(); signatures=defaultdict(set);endpoint_splits=defaultdict(set);patch_splits=defaultdict(set)
    evidence=None
    if verify_native:
        import sqlite3
        cache=cache or manifest.get('audit_cache')
        if not cache:raise ValueError('native audit requires --cache with full working records')
        evidence=sqlite3.connect(Path(cache).resolve().as_uri()+'?mode=ro',uri=True)
    total=sum(manifest['variants'].values());completed=0;emit('audit',0,total)
    for split in SPLITS:
        path=root/(split+'.jsonl')
        if file_sha(path)!=manifest['files'].get(path.name):
            issues.append({'split':split,'error':'file hash mismatch'})
        with path.open(encoding='utf-8') as stream:
            for line in stream:
                row=json.loads(line); counts[split]+=1;completed+=1;emit('audit',completed,total)
                try:
                    if set(row)!=set(IDENTITY+CONTENT):raise ValueError('unexpected training fields')
                    if any(not isinstance(v,str) or not v.strip() for v in row.values()):raise ValueError('empty training field')
                    if row['sample_id'] in ids:raise ValueError('duplicate sample_id')
                    ids.add(row['sample_id'])
                    from .store import raw_source_endpoint_hash
                    for side in ('before','after'):endpoint_splits[raw_source_endpoint_hash(row['source_'+side])].add(split)
                    patch_splits[row['project'],row['patch_id']].add(split)
                    for prefix in ('source_normalized','patchir'):
                        roundtrip(row[prefix+'_diff'],row[prefix+'_before'],row[prefix+'_after'])
                        if not changed(row[prefix+'_diff']):raise ValueError('empty training patch')
                    if evidence is not None:
                        stored=evidence.execute('SELECT payload,result,status,split FROM rows WHERE sid=?',(row['sample_id'],)).fetchone()
                        if not stored or stored[2]!='ok' or stored[3]!=split:raise ValueError('working evidence missing or wrong split')
                        source=json.loads(stored[0]);result=json.loads(stored[1]);combined={**source,**result}
                        if training_row(combined)!=row:raise ValueError('training row differs from working evidence')
                        from .common import validate_row
                        validate_row(source,split)
                        from .assembly_upgrade import reextract_row
                        fresh=reextract_row(source,assembly_format=source['normalization_quality']['assembly_format'],
                            assembly_data_mode=source['normalization_quality']['assembly_data_mode'],opt=opt,objdump=objdump)
                        for key in ('assembly_raw_before','assembly_raw_after','assembly_normalized_before','assembly_normalized_after'):
                            if fresh[key]!=source[key]:raise ValueError('ELF re-render differs: '+key)
                        counts['binary_samples_reverified']+=1
                    # Guard direct ASM->C and PatchIR->C supervision again after projection.
                    for kind,inp in [('asm',[row['assembly_normalized_before'],row['assembly_normalized_after']]),
                                     ('patchir',row['patchir_diff'])]:
                        signatures[kind,digest(inp)].add((split,digest(row['source_normalized_diff'])))
                    signatures['asm_to_patchir',digest([row['assembly_normalized_before'],row['assembly_normalized_after']])].add((split,digest(row['patchir_diff'])))
                except (ValueError,KeyError,TypeError,OSError,RuntimeError) as e:
                    issues.append({'split':split,'error':str(e)})
        if counts[split]!=manifest['variants'].get(split,0):
            issues.append({'split':split,'error':'row count mismatch'})
    if any(len(values)>1 for values in signatures.values()):
        issues.append({'error':'task input conflict or cross split'})
    if any(len(s)>1 for s in endpoint_splits.values()):issues.append({'error':'raw source endpoint across splits'})
    if any(len(s)>1 for s in patch_splits.values()):issues.append({'error':'patch group across splits'})
    if evidence is not None:evidence.close()
    return {'counts':dict(counts),'issues':issues,'scope':'16 fields, file hashes, diff roundtrip, task conflicts; original Clang18 ELF/IR/context reverified and ASM re-rendered' if verify_native else '16 fields, file hashes, diff roundtrip and task conflicts'}
