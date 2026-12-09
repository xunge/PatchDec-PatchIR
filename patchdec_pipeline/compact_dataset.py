"""Independent compact address publication; frozen V2 exporter stays unchanged."""
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import fcntl
import json
from pathlib import Path
import shutil
import sqlite3
import tempfile
from rich.progress import Progress
from patchir.lite_v2 import canonical_rules,project_pair_v2,project_v2,RULE_VERSION,WARNING,RULES
from patchir.compact_address import VERSION as PROFILE_VERSION,GRAMMAR
from .common import SPLITS,dump,digest,file_sha,write_json,roundtrip
from .minimal import training_row
from .project_dataset import FIELDS,_paths,_validate,_eligibility,_publish


class Unavailable:
    def __init__(self,reason):self.reason=reason
    def rewrite(self,line):return line,self.reason


def cache_identity(cache):
    if not cache:return None
    p=Path(cache).resolve()
    with sqlite3.connect(p.as_uri()+'?mode=ro',uri=True) as db:
        return {'path':str(p),'records_sha256':digest(db.execute('SELECT sid,split,status,payload,result FROM rows ORDER BY sid').fetchall())}


def contexts_for(row,split,cache,helper):
    if not cache:return {},['no original LLVM work cache supplied']
    try:
        with sqlite3.connect(Path(cache).resolve().as_uri()+'?mode=ro',uri=True) as db:
            found=db.execute('SELECT payload,result,status,split FROM rows WHERE sid=?',(row['sample_id'],)).fetchone()
        if not found or found[2:]!=('ok',split):raise ValueError('missing matching Full cache record')
        upstream={**json.loads(found[0]),**json.loads(found[1])}
        if training_row(upstream)!=row:raise ValueError('Full/cache identity or text mismatch')
        quality=upstream.get('patchir_quality',{})
        if quality.get('engine_llvm_major')!=18 or not quality.get('original_modules_verified') or not quality.get('native_full_modules_verified'):
            raise ValueError('missing verified LLVM18 context proof')
        if not helper:raise ValueError('no LLVM18 layout helper supplied')
        from patchir.compact_address import CompactAddressContext as AddressContext
        result={};diagnostics=[]
        for side in ('before','after'):
            try:result[side]=AddressContext(upstream['metadata']['module_ir_'+side],upstream['normalization_context_used'][side]['ir_sha256'],helper)
            except (ValueError,KeyError,OSError) as exc:result[side]=Unavailable(str(exc));diagnostics.append(side+': '+str(exc))
        return result,diagnostics
    except (ValueError,KeyError,OSError,sqlite3.Error) as exc:
        return {s:Unavailable(str(exc)) for s in ('before','after')},[str(exc)]


def _project_v2(item,rules,cache,helper):
    split,line,raw=item;full=None
    try:
        row=json.loads(raw);_validate(row);full=dump(row)
        contexts,diagnostics=contexts_for(row,split,cache,helper) if 'normalize-address-expressions' in rules else ({},[])
        pair=project_pair_v2(row['patchir_before'],row['patchir_after'],rules,contexts)
        q=pair['projection_quality'];q['context_diagnostics']=diagnostics
        q['address_proofs']={s:getattr(c,'proofs',[]) for s,c in contexts.items()}
        if not q['success']:raise ValueError(str(q['errors']))
        result=dict(row)
        for s in ('before','after','diff'):result['patchir_'+s]=pair['patchir_lite_'+s]
        for s in ('before','after'):
            repeated,rq=project_v2(result['patchir_'+s],rules,contexts.get(s))
            if not rq['success'] or repeated!=result['patchir_'+s]:raise ValueError('V2 projection not idempotent')
        q['checks']['idempotent']=True
        return split,line,full,dump(result),dump(q),None
    except Exception as exc:return split,line,full,None,None,type(exc).__name__+': '+str(exc)


def _identity(source,output,rules,cache,helper):
    from patchir import lite,lite_v2,lite_v2_address,minimal_diff,compact_address
    modules=[Path(__file__),Path(lite.__file__),Path(lite_v2.__file__),Path(lite_v2_address.__file__),Path(compact_address.__file__),Path(__file__).parents[1]/'cpp/CompactLayout.cpp',Path(minimal_diff.__file__),Path(__file__).with_name('project_dataset.py')]
    return {'inputs':{s:{'path':str(p),'sha256':file_sha(p)} for s,p in _paths(source).items()},
            'source_manifest':file_sha(source/'manifest.json') if source.is_dir() and (source/'manifest.json').exists() else None,
            'code':{str(p):file_sha(p) for p in modules},'cache':cache_identity(cache),
            'helper':{'path':str(Path(helper).resolve()),'sha256':file_sha(helper)} if helper else None,
            'rules':list(rules),'output':str(output),'profile':'lite-v2-compact-address'}


def project_dataset_compact(input,output,rules=(),*,work_cache=None,layout_helper=None,jobs=1,batch_size=32,progress=True,resume=False,work_root=None):
    rules=canonical_rules(rules);source=Path(input).resolve();output=Path(output).resolve()
    if jobs<1 or batch_size<1:raise ValueError('positive jobs/batch-size required')
    if source==output or source in output.parents or output in source.parents:raise ValueError('independent output required')
    if output.exists():raise FileExistsError(output)
    upstream=json.loads((source/'manifest.json').read_text()) if source.is_dir() and (source/'manifest.json').exists() else {}
    if upstream.get('patchir_profile','full')!='full' or upstream.get('provenance',{}).get('view')=='native' or upstream.get('view')=='native':
        raise ValueError('V2 must start from model Full, not native/V1/V2')
    frozen=_identity(source,output,rules,work_cache,layout_helper)
    work=Path(work_root).resolve() if work_root else output.with_name(output.name+'.projection-work')
    if work==source or source in work.parents or work in source.parents or work==output or output in work.parents or work in output.parents:
        raise ValueError('independent work directory required')
    work.mkdir(parents=True,exist_ok=True)
    with (work/'lock').open('a') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise RuntimeError('V2 projection already running') from None
        with sqlite3.connect(work/'journal.sqlite') as db:
            db.execute('CREATE TABLE IF NOT EXISTS meta(identity TEXT)')
            old=db.execute('SELECT identity FROM meta').fetchone()
            if old:
                if not resume or old[0]!=dump(frozen):raise ValueError('resume identity mismatch or resume not requested')
            else:db.execute('INSERT INTO meta VALUES (?)',(dump(frozen),))
            db.execute('CREATE TABLE IF NOT EXISTS rows(split TEXT,line INTEGER,full TEXT,lite TEXT,quality TEXT,error TEXT,PRIMARY KEY(split,line))');db.commit()
            paths=_paths(source);total=sum(sum(bool(l.strip()) for l in p.open()) for p in paths.values())
            with Progress(disable=not progress) as bar,ThreadPoolExecutor(max_workers=jobs) as pool:
                task=bar.add_task('Project Compact Address',total=total);batch=[]
                def flush():
                    futures=[pool.submit(_project_v2,item,rules,work_cache,layout_helper) for item in batch]
                    for f in futures:db.execute('INSERT OR REPLACE INTO rows VALUES (?,?,?,?,?,?)',f.result());bar.advance(task)
                    db.commit();batch.clear()
                for split,path in paths.items():
                    for line,raw in enumerate(path.open(),1):
                        if not raw.strip():continue
                        if db.execute('SELECT 1 FROM rows WHERE split=? AND line=?',(split,line)).fetchone():bar.advance(task);continue
                        batch.append((split,line,raw))
                        if len(batch)>=batch_size:flush()
                if batch:flush()
            if _identity(source,output,rules,work_cache,layout_helper)!=frozen:raise ValueError('input/code/context changed during projection')
            _eligibility(db);output.parent.mkdir(parents=True,exist_ok=True)
            stage=Path(tempfile.mkdtemp(prefix=output.name+'.tmp-',dir=output.parent))
            try:
                counts,reports,common=_publish(db,stage)
                for p in (stage/'common').glob('*/lite'):
                    m=json.loads((p/'manifest.json').read_text());m.update(patchir_profile='lite-v2-compact-address',patchir_profile_version=PROFILE_VERSION,rules=list(rules),rule_version=RULE_VERSION)
                    write_json(p/'manifest.json',m);p.rename(p.with_name('lite-v2-compact-address'))
                impacts=Counter();skips=Counter();layouts={}
                for (payload,) in db.execute('SELECT quality FROM rows WHERE error IS NULL'):
                    q=json.loads(payload)
                    for side,proofs in q.get('address_proofs',{}).items():
                        for proof in proofs:
                            result=proof['result'];layouts[proof['module_sha256']]=result['layout']
                    for side in ('before','after'):
                        for rule,impact in q[side]['rule_impacts'].items():impacts[rule]+=impact['changed_input_lines']
                        for skip in q[side]['skipped']:skips[skip['rule']+': '+skip['reason']]+=1
                manifest={'version':'patchdec-training-minimal-v2','fields':list(FIELDS),'patchir_profile':'lite-v2-compact-address',
                    'patchir_profile_version':PROFILE_VERSION,'projection_rule_version':RULE_VERSION,'rules':list(rules),'rule_order':list(rules),
                    'disabled_rules':[r for r in RULES if r not in rules],
                    'parameters':{
                        'strip-inferred-attributes':{'implementation':'frozen Lite V1 1.0/rule1','code_sha256':frozen['code'][str(Path(__file__).parents[1]/'patchir/lite.py')]},
                        'strip-lifetime-intrinsics':{'operations':['llvm.lifetime.start.pN','llvm.lifetime.end.pN'],'signature':'unassigned call void (i64 constant, matching-AS simple pointer with only known inferred/align attributes); ABI/unknown argument attributes preserved by retaining the call'},
                        'abstract-arithmetic-flags':{'add/sub/mul/shl':['nuw','nsw'],'zext':['nneg'],'freeze_inbounds_abi_atomic_preserved':True},
                        'normalize-memory-intrinsics':{'operations':['memset','memcpy','memmove'],'grammar':'op(original typed destination, original typed source/value, typed length, i1 volatile)','unsupported':'preserve'},
                        'normalize-address-expressions':{'grammar':GRAMMAR+'; fallback addr.calc[.inbounds](typed_base,index_bits=N,offset=C,terms=[iW value * scale,...])',
                            'arithmetic':'sign-extend/truncate indices to N; modulo 2^N offsets; pointer addition updates low N bits and preserves higher bits',
                            'inbounds':'preserved only for native-proven single nonzero contribution; other paths stay raw',
                            'engine':'LLVM18 DataLayout/GEP collectOffset/StructLayout; no named model type alias guessing'}},
                    'address_protocol':{'version':PROFILE_VERSION,'grammar':GRAMMAR,'defaults_are_module_verified':True,'compact_defaults':{'address_space':0,'pointer_bits':64,'index_bits':64,'dynamic_index_type':'i64'},'module_layouts':layouts,'fallback':'typed addr.calc or original GEP','inbounds':'single nonzero native contribution; signed multiply/add overflow and original object bounds remain poison constraints'},
                    'warning':WARNING,'patchir_projection_executable':False,'source_dataset':str(source),
                    'source_dataset_version':upstream.get('version','unknown'),'provenance':upstream.get('provenance',{}),
                    'stable_sample_identity':'inherited unchanged','split_seed':upstream.get('split_seed'),'variants':{s:counts[s] for s in SPLITS},
                    'projection_failures':counts['failed'],'observability':{k:counts[k] for k in ('empty_lite_diff','full_change_removed_by_attributes','asm_visible_lite_empty','full_and_lite_empty')},
                    'note':'full_change_removed_by_attributes is legacy generic projection-only empty count; V2 may remove lifetime/flags too',
                    'rule_changed_input_lines':dict(impacts),'fallback_reasons':dict(skips),'task_reports':{t:{k:v for k,v in r.items() if k!='quarantine'} for t,r in reports.items()},
                    'paired_common_rows':common,'direct_baseline':'direct/asm_to_c','frozen_identity':frozen,
                    'files':{s+'.jsonl':file_sha(stage/(s+'.jsonl')) for s in SPLITS}}
                write_json(stage/'manifest.json',manifest)
                checked=audit_compact(stage,source,work_cache=work_cache,layout_helper=layout_helper)
                if checked['issues']:raise ValueError('V2 audit failed: '+str(checked['issues'][:3]))
                write_json(stage/'audit.json',checked);stage.rename(output);return manifest
            finally:
                if stage.exists():shutil.rmtree(stage)


def audit_compact(input,full,*,work_cache=None,layout_helper=None):
    root=Path(input);manifest=json.loads((root/'manifest.json').read_text());issues=[];counts=Counter();ids=set()
    try:
        frozen=manifest['frozen_identity']
        if _identity(Path(full).resolve(),Path(frozen['output']),manifest['rules'],work_cache,layout_helper)!=frozen:
            issues.append('source/code/context frozen identity mismatch')
    except (ValueError,OSError,sqlite3.Error) as exc:issues.append(str(exc))
    refs={}
    for s,p in _paths(full).items():
        for line in p.open():
            if line.strip():
                r=json.loads(line);refs[r['sample_id']]=(s,r)
    for split,path in _paths(root).items():
        if file_sha(path)!=manifest['files'].get(path.name):issues.append('file hash mismatch: '+path.name)
        for n,line in enumerate(path.open(),1):
            try:
                row=json.loads(line);_validate(row)
                if row['sample_id'] in ids:raise ValueError('duplicate sample identity')
                ids.add(row['sample_id']);s,r=refs[row['sample_id']]
                if s!=split:raise ValueError('split changed')
                if any(row[k]!=r[k] for k in FIELDS if not k.startswith('patchir_')):raise ValueError('non-PatchIR field changed')
                result=_project_v2((split,n,dump(r)),manifest['rules'],work_cache,layout_helper)
                if result[-1] or json.loads(result[3])!=row:raise ValueError('rule/context projection mismatch: '+str(result[-1]))
                counts[split]+=1
            except (ValueError,KeyError,TypeError) as exc:issues.append({'split':split,'line':n,'error':str(exc)})
        if counts[split]!=manifest['variants'].get(split,0):issues.append('row count mismatch')
    return {'issues':issues,'counts':dict(counts),'scope':'V2 model projection rules/SSA/CFG/PHI/diff consistency; not native LLVM equivalence'}
