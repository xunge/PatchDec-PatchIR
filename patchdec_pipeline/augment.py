"""Use the original PatchIR engine on verified complete historical LLVM modules."""
import hashlib
import json
import re
import shutil
import tempfile
from pathlib import Path
from patchir.comparison import compare
from patchir.presentation import main_function, function_text, model_function_text
from patchir.toolchain import Toolchain
from .common import SIDES, changed, full_diff, roundtrip, project_symbols, file_sha, write_json, digest


def resolve_unit(raw, root, maps):
    p=Path(raw)
    if not p.is_absolute():p=Path(root)/p
    for old,new in sorted(maps,key=lambda x:len(x[0]),reverse=True):
        try: p=Path(new)/p.relative_to(old);break
        except ValueError:continue
    return p.resolve()


def snapshot_module(row, side, dest, cfg):
    raw=row['metadata']['module_ir_'+side]
    p=resolve_unit(raw,cfg['unit_root'],cfg['unit_maps'])
    expected=row['normalization_context_used'][side]['ir_sha256']
    if not re.fullmatch(r'[0-9a-f]{64}',expected):raise ValueError('invalid captured IR hash')
    if not p.is_file():raise FileNotFoundError('missing module: '+str(p))
    if not 0<p.stat().st_size<=cfg['max_module_mb']*1024*1024:raise ValueError('module size limit: '+str(p))
    shutil.copyfile(p,dest)
    if file_sha(dest)!=expected:raise ValueError('captured IR hash mismatch: '+side)
    return {'path':str(p),'sha256':expected,'bytes':dest.stat().st_size}


def headers(path):
    # Full textual IR modules, no .bc or function snippets. Compare only
    # explicitly recorded module target information, not source filenames.
    with path.open(encoding='utf-8') as f:
        out={}
        for line in f:
            if line.startswith(('target datalayout =','target triple =')):
                k,v=line.split('=',1);out[k.strip()]=v.strip()
            if line.startswith('define '):break
    return out


def load_fn(path,name):
    data=json.loads(path.read_text())
    return main_function(data,name),data


def augment(row,cfg):
    """A failure affects only IR augmentation, never the source/ASM baseline."""
    tc=Toolchain(Path(cfg['plugin']),cfg['opt'],cfg['timeout'])
    target=row['function_name']
    with tempfile.TemporaryDirectory(prefix='patchir-',dir=cfg.get('scratch')) as tmp:
        d=Path(tmp); inputs={}
        for side in SIDES:
            inputs[side]=snapshot_module(row,side,d/(side+'.ll'),cfg)
        if headers(d/'before.ll')!=headers(d/'after.ll'):raise ValueError('different target triple or datalayout')
        # The full inputs and every transformed native module pass the LLVM
        # verifier. Full module context is essential for constants and layouts.
        for side in SIDES:tc.verify(d/(side+'.ll'))
        p=d/'pair'
        metrics=compare(tc,d/'before.ll',d/'after.ll',p,raw=cfg['raw'],function=target)
        a,aa=load_fn(p/'before.pir.json',target)
        b,bb=load_fn(p/'after.pir.json',target)
        u,_=load_fn(p/'after.unaligned.pir.json',target)
        # Native function text retains native operations and attributes, but
        # still requires its full module to execute. Model view is deliberately lossy.
        native_a,native_b=function_text(a),function_text(b)
        renderer=model_function_text if cfg['view']=='model' else function_text
        x,y=renderer(a),renderer(b)
        x,y,mapping=project_symbols(x,y,row)
        # Measure unaligned vs aligned in the *same* projection; this isolates
        # naming/layout effects from the earlier SROA/CFG passes.
        ux,uy,_=project_symbols(renderer(a),renderer(u),row)
        patch=full_diff(x,y);roundtrip(patch,x,y)
        unaligned=full_diff(ux,uy);roundtrip(unaligned,ux,uy)
        native_patch=full_diff(native_a,native_b);roundtrip(native_patch,native_a,native_b)
        alignment=json.loads((p/'alignment.json').read_text())
        quality=alignment['quality'].get(target,{})
        flags=[]
        if not changed(patch):flags.append('empty_patchir_with_nonempty_c_patch')
        if cfg['view']=='model' and not quality.get('model_cost_available',True):flags.append('model_view_unavailable')
        unsupported={side:meta.get('unsupported_normalization',[]) for side,meta in zip(SIDES,(aa,bb))}
        if any(msg.startswith(target+': ') for messages in unsupported.values() for msg in messages):
            flags.append('unsupported_normalization_in_target')
        baseline=changed(row['llvm_ir_normalized_diff'])
        report={'eligible':not flags,'flags':flags,'view':cfg['view'],'raw_pipeline':cfg['raw'],
                'native_full_modules_verified':True,'original_modules_verified':True,
                'projection_is_executable':False,'equivalence_proof':False,
                'diff_roundtrip':True,'function':target,'input_modules':inputs,
                'native_module_sha256':{side:file_sha(p/(side+'.pir')) for side in SIDES},
                'unsupported_normalization':unsupported,
                'baseline_changed_lines':baseline,'unaligned_view_changed_lines':changed(unaligned),
                'patchir_changed_lines':changed(patch),'native_function_changed_lines':changed(native_patch),
                'patchir_vs_baseline_reduction':1-changed(patch)/baseline if baseline else None,
                'alignment_quality':quality,'unresolved_globals':quality.get('unresolved_globals',{}),
                'original_ir_llvm_major': 'historical input; see capture metadata',
                'engine_llvm_major':18,'full_module_metrics':{k:v for k,v in metrics.items() if k not in ('cases',)}}
        # Optional, uniquely addressed audit directories; preserve artifacts
        # atomically. No large native artifacts are copied by default.
        if cfg.get('audit_dir'):
            root=Path(cfg['audit_dir']);root.mkdir(parents=True,exist_ok=True)
            dest=root/digest(row['sample_id'])
            stage=Path(tempfile.mkdtemp(prefix='.audit-',dir=root))
            try:
                for f in ('before.pir','after.pir','before.pir.json','after.pir.json','after.unaligned.pir','alignment.json','run.json','metrics.json','diagnostics.json'):
                    shutil.copy2(p/f,stage/f)
                for name,text in [('patchir_before.txt',x),('patchir_after.txt',y),('patchir.diff',patch),('native.diff',native_patch)]:
                    (stage/name).write_text(text)
                write_json(stage/'projection.json',mapping);write_json(stage/'quality.json',report)
                if dest.exists():
                    # Existing audit can be from an interrupted cache commit.
                    old=json.loads((dest/'quality.json').read_text())
                    if any(old.get(k)!=report.get(k) for k in ('input_modules','view','raw_pipeline','patchir_changed_lines','native_module_sha256')) or file_sha(dest/'patchir.diff')!=file_sha(stage/'patchir.diff'):
                        raise ValueError('existing audit directory differs; use a new audit root')
                else:stage.rename(dest)
                report['audit_directory']=str(dest)
            finally:
                if stage.exists():shutil.rmtree(stage)
        result={'patchir_before':x,'patchir_after':y,'patchir_diff':patch,
                'patchir_native_before':native_a,'patchir_native_after':native_b,'patchir_native_diff':native_patch,
                'patchir_symbol_mapping':mapping,'patchir_quality':report}
        if cfg.get('patchir_profile','full')=='lite':
            if cfg.get('view','model')!='model':
                raise ValueError('PatchIR-Lite requires the model view')
            from patchir.lite import project_pair
            # Full remains the immutable primary cache evidence. A failed Lite
            # projection cannot invalidate the direct ASM-to-C candidate.
            result['patchir_lite']=project_pair(x,y)
        from .visibility import visibility
        result['input_observability']=visibility(row,result)
        return result
