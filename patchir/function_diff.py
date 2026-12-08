"""Complete function diffs and separate semantic audit artifacts."""
from pathlib import Path
import json
import shutil
import tempfile
from .errors import PatchIRError
from .artifacts import write_json, publish
from .comparison import compare, diff
from .metrics import changed_lines
from .presentation import main_function, function_text, model_function_text, diff_body
from .diagnostics import load_policy


def function_diff(tc, before, after, output, function=None, lossless=False, audit=None,
                  diagnostic_lines=False, diagnostic_policy=None):
    """Publish only the selected complete function patch; verify full modules internally."""
    before,after,output=map(lambda p:Path(p).resolve(),(before,after,output))
    if lossless and (diagnostic_lines or diagnostic_policy is not None):
        raise PatchIRError('diagnostic projection cannot be combined with --lossless')
    rules=load_policy(diagnostic_lines,diagnostic_policy)
    if diagnostic_policy is not None:
        policy_path=Path(diagnostic_policy).resolve()
        if policy_path==output or (audit is not None and
                (policy_path==Path(audit).resolve() or Path(audit).resolve() in policy_path.parents)):
            raise PatchIRError('output and audit must not overwrite the diagnostic policy')
    if output in (before,after):
        raise PatchIRError('input and output paths must be distinct')
    if audit is not None:
        audit=Path(audit).resolve()
        if any(p==audit or audit in p.parents for p in (before,after,output)):
            raise PatchIRError('audit directory must not contain inputs or diff output')
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.function-',dir=output.parent) as td:
        d=Path(td)
        compare(tc,before,after,d/'pair')
        a=json.loads((d/'pair/before.pir.json').read_text())
        b=json.loads((d/'pair/after.pir.json').read_text())
        left=main_function(a,function);right=main_function(b,function)
        if left['name']!=right['name']:
            raise PatchIRError('before/after main function names differ; specify --function NAME')
        use_model=not lossless
        hidden={'before':[],'after':[]}
        for side,f in [('before',left),('after',right)]:
            text=model_function_text(f,rules,hidden[side]) if use_model else function_text(f)
            (d/side).write_text(text)
        report=json.loads((d/'pair/run.json').read_text())
        report.update(projection_applied=use_model,
                      projection_lines={side:len((d/side).read_text().splitlines()) for side in ('before','after')})
        patch=diff(d/'before',d/'after')
        report['model_changed_lines']=changed_lines(patch)
        quality=json.loads((d/'pair/alignment.json').read_text())['quality'].get(left['name'],{})
        report['alignment_quality']=quality
        report['diagnostic_rules']=rules
        report['hidden_diagnostic_operands']=hidden
        report['full_ir_metrics']=json.loads((d/'pair/metrics.json').read_text())
        write_json(d/'pair/run.json',report)
        (d/'patch.diff').write_text(diff_body(patch))
        if audit is not None:
            audit.mkdir(parents=True,exist_ok=True)
            shutil.copy2(before,d/'before.original.ll')
            shutil.copy2(after,d/'after.original.ll')
            write_json(d/'model-policy.json',{
                'view':('model-diagnostic-v1' if rules else 'model-v1') if use_model else 'lossless-function',
                'function':left['name'], 'equivalence_proof':False,
                'diagnostic_rules':rules, 'hidden_diagnostic_operands':hidden,
                'removed':['instruction metadata attachments','noundef','ordinary align','tail hint','attribute group references'] if use_model else [],
                'normalized':['__assert_fail constant source filename -> <source-file>'] if use_model else [],
                'warning':'Assertion filename and optional diagnostic integer normalization hide output differences. Unresolved globals have no known content. Model view can hide contract-only differences. Byte offsets do not retain all intermediate GEP inbounds constraints. Use full PIR and originals for semantic review.'})
            files=[(d/f,audit/f) for f in ('before.original.ll','after.original.ll','model-policy.json')]
            files.extend((d/'pair'/f,audit/f) for f in ('before.pir','after.pir','before.pir.json','after.pir.json','after.unaligned.pir','after.unaligned.pir.json','after.names.pir','after.names.pir.json','after.layout.pir','after.layout.pir.json','alignment.json','patch.diff','run.json'))
        else: files=[]
        files.append((d/'patch.diff',output))
        publish(files)
    return {'output':str(output),'function':left['name'],
            'scope':'lossy model view, not an equivalence oracle' if use_model else 'lossless function body',
            'changed_lines':changed_lines(patch), 'alignment_quality':quality,
            'diagnostic_operands_hidden':{side:len(values) for side,values in hidden.items()}}

