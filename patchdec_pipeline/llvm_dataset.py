"""Publish source/ASM pairs with byte-exact, verified original LLVM modules."""
from collections import Counter, defaultdict
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from .common import SPLITS, SIDES, changed, digest, file_sha, roundtrip, write_json
from .progress import emit
from .store import raw_source_endpoint_hash, report

FIELDS=tuple(('sample_id project patch_id optimization source_before source_after '
              'source_normalized_before source_normalized_after source_normalized_diff '
              'assembly_raw_before assembly_raw_after assembly_normalized_before '
              'assembly_normalized_after llvm_ir_before llvm_ir_after').split())
VERSION='patchdec-full-llvm-v1'


def verify_module(data, opt, timeout, verified):
    """Verify original bytes on stdin; never use LLVM's reprinted output."""
    sha=hashlib.sha256(data).hexdigest()
    if sha not in verified:
        result=subprocess.run([opt,'-passes=verify','-disable-output','-'],input=data,
                              stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=timeout)
        if result.returncode:
            raise ValueError('LLVM verifier failed: '+result.stderr.decode('utf-8',errors='replace')[-2000:])
        verified.add(sha)
    return sha


def training_row(row, unit_root, opt='opt-18', timeout=300, verified=None):
    verified=set() if verified is None else verified
    out={}
    for key in FIELDS:
        if key.startswith('llvm_ir_'):
            side=key.removeprefix('llvm_ir_')
            path=Path(row['metadata']['module_ir_'+side])
            if not path.is_absolute():path=Path(unit_root)/path
            expected=row['normalization_context_used'][side]['ir_sha256']
            if not isinstance(expected,str) or not re.fullmatch('[0-9a-f]{64}',expected):
                raise ValueError('invalid captured IR hash: '+side)
            data=path.read_bytes()
            if hashlib.sha256(data).hexdigest()!=expected:
                raise ValueError('captured IR hash mismatch: '+side)
            value=data.decode('utf-8')
            if not value.strip():raise ValueError('empty module: '+side)
            verify_module(data,opt,timeout,verified)
        else:
            value=row.get(key.replace('source_normalized','source_canonical'))
        if not isinstance(value,str) or not value.strip():raise ValueError('missing training field: '+key)
        out[key]=value
    roundtrip(out['source_normalized_diff'],out['source_normalized_before'],out['source_normalized_after'])
    if not changed(out['source_normalized_diff']):raise ValueError('empty source patch')
    return out


def publish_llvm(db, out, unit_root, opt='opt-18', timeout=300, provenance=None):
    """Apply existing source/ASM gates, without requiring any augmentation result."""
    out=Path(out).resolve()
    if out.exists():raise FileExistsError(out)
    out.parent.mkdir(parents=True,exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix=out.name+'.tmp-',dir=out.parent))
    counts=Counter();rejected=Counter();errors=[];verified=set()
    total=db.execute('SELECT COUNT(*) FROM rows').fetchone()[0]
    try:
        with ExitStack() as stack:
            streams={s:stack.enter_context((stage/(s+'.jsonl')).open('w',encoding='utf-8',newline='\n')) for s in SPLITS}
            emit('export-llvm',0,total)
            for n,(sid,split,payload,selected) in enumerate(db.execute('SELECT sid,split,payload,selected FROM rows ORDER BY split,sid'),1):
                if not selected:
                    rejected['global_source_asm_gate']+=1
                else:
                    try:row=training_row(json.loads(payload),unit_root,opt,timeout,verified)
                    except (ValueError,KeyError,TypeError,OSError,subprocess.SubprocessError) as e:
                        rejected['invalid_complete_module_or_record']+=1
                        if len(errors)<100:errors.append({'sample_id':sid,'error':str(e)})
                    else:
                        streams[split].write(json.dumps(row,ensure_ascii=False)+'\n');counts[split]+=1
                emit('export-llvm',n,total)
        if not sum(counts.values()):raise ValueError('no eligible complete LLVM samples: '+str(errors[:5]))
        manifest={'version':VERSION,'fields':list(FIELDS),'compiler_major':18,
                  'variants':{s:counts[s] for s in SPLITS},'rejected':dict(rejected),
                  'rejection_examples':errors,'index':report(db),
                  'llvm_ir':{'scope':'complete original compilation module','byte_exact':True,
                             'captured_sha256_checked':True,'verifier':'opt -passes=verify -disable-output',
                             'verified_unique_modules':len(verified),'simplified':False},
                  'source_normalization':'existing V3.2.3 canonical normalization',
                  'files':{s+'.jsonl':file_sha(stage/(s+'.jsonl')) for s in SPLITS},
                  'provenance':provenance or {}}
        write_json(stage/'manifest.json',manifest)
        checked=audit_llvm(stage,opt,timeout,verified)
        if checked['issues']:raise ValueError('complete LLVM audit failed: '+str(checked['issues'][:5]))
        stage.rename(out)
        return manifest
    finally:
        if stage.exists():shutil.rmtree(stage)


def audit_llvm(root, opt='opt-18', timeout=300, verified=None):
    root=Path(root);manifest=json.loads((root/'manifest.json').read_text())
    issues=[];counts=Counter();ids=set();endpoints=defaultdict(set);patches=defaultdict(set);asm=defaultdict(set)
    verified=set() if verified is None else verified
    if manifest.get('version')!=VERSION or manifest.get('fields')!=list(FIELDS):
        issues.append({'error':'unexpected dataset schema'})
    for split in SPLITS:
        path=root/(split+'.jsonl')
        if file_sha(path)!=manifest['files'].get(path.name):issues.append({'split':split,'error':'file hash mismatch'})
        with path.open(encoding='utf-8') as stream:
            for line in stream:
                counts[split]+=1
                try:
                    row=json.loads(line)
                    if set(row)!=set(FIELDS):raise ValueError('unexpected training fields')
                    if any(not isinstance(v,str) or not v.strip() for v in row.values()):raise ValueError('empty training field')
                    if row['sample_id'] in ids:raise ValueError('duplicate sample_id')
                    ids.add(row['sample_id'])
                    roundtrip(row['source_normalized_diff'],row['source_normalized_before'],row['source_normalized_after'])
                    if not changed(row['source_normalized_diff']):raise ValueError('empty source patch')
                    for side in SIDES:
                        verify_module(row['llvm_ir_'+side].encode('utf-8'),opt,timeout,verified)
                        endpoints[raw_source_endpoint_hash(row['source_'+side])].add(split)
                    patches[row['project'],row['patch_id']].add(split)
                    asm[digest([row['assembly_normalized_before'],row['assembly_normalized_after']])].add((split,digest(row['source_normalized_diff'])))
                except (ValueError,KeyError,TypeError,OSError,subprocess.SubprocessError) as e:
                    issues.append({'split':split,'error':str(e)})
        if counts[split]!=manifest['variants'].get(split):issues.append({'split':split,'error':'row count mismatch'})
    if any(len(v)>1 for v in endpoints.values()):issues.append({'error':'raw source endpoint across splits'})
    if any(len(v)>1 for v in patches.values()):issues.append({'error':'patch group across splits'})
    if any(len(v)>1 for v in asm.values()):issues.append({'error':'ASM task conflict or cross split'})
    return {'counts':{s:counts[s] for s in SPLITS},'issues':issues,'verified_unique_modules':len(verified)}
