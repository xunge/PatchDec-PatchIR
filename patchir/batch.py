"""Validated manifests, independent pair execution and aggregate metrics."""
from pathlib import Path
import json
from .errors import PatchIRError
from .artifacts import write_json
from .comparison import compare
from .metrics import summarize


def batch(tc, manifest, directory, raw=False):
    manifest=Path(manifest).resolve(); directory=Path(directory).resolve()
    cases=json.loads(manifest.read_text())
    if not isinstance(cases,list): raise PatchIRError('manifest must be a JSON array')
    if directory == manifest or directory in manifest.parents:
        raise PatchIRError('manifest must be outside the output directory')
    ids=set()
    for case in cases:
        if not isinstance(case,dict): raise PatchIRError('manifest cases must be objects')
        name=case.get('id','')
        if not isinstance(name,str) or not name or name in ('.','..','summary.json') or '/' in name or '\\' in name or name in ids:
            raise PatchIRError('case IDs must be unique simple directory names')
        if not all(isinstance(case.get(k),str) for k in ('before','after')):
            raise PatchIRError('each case requires before and after paths')
        for key in ('before','after'):
            source=(manifest.parent/case[key]).resolve()
            if source == directory or directory in source.parents:
                raise PatchIRError('all batch inputs must be outside the output directory')
        case_output=directory/name
        if case_output.resolve() != case_output:
            raise PatchIRError('batch case output directories must not be symlinks')
        ids.add(name)
    directory.mkdir(parents=True,exist_ok=True); rows=[]
    for case in cases:
        try:
            m=compare(tc,manifest.parent/case['before'],manifest.parent/case['after'],
                      directory/case['id'],case.get('label','unknown'),raw)
            rows.append({**m,'id':case['id'],'status':'ok',
                         'optimization_pair':bool(case.get('optimization_pair',False))})
        except (PatchIRError,OSError,ValueError) as e:
            rows.append({'id':case['id'],'status':'error','error':str(e)})
    report=summarize(rows); write_json(directory/'summary.json',report)
    return report

