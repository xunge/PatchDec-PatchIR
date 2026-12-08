#!/usr/bin/env python3
"""Evaluate before/after .ll pairs with matching compiler and optimization tags.

No cross-level comparisons and no execution of arbitrary dataset programs.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from patchir.driver import Toolchain,PatchIRError,compare,normalize,write_json

PATTERN=re.compile(r'before_([A-Za-z0-9_.+-]+)_(o[0-3sz])\.ll')


def evaluate_dataset(source, output, tc, baseline=None):
    source,output=Path(source).resolve(),Path(output).resolve()
    if not source.is_dir(): raise PatchIRError(f'dataset directory missing: {source}')
    if source==output or source in output.parents or output in source.parents:
        raise PatchIRError('dataset and output directory trees must be disjoint')
    pairs=[]
    for before in sorted(source.glob('before_*.ll')):
        m=PATTERN.fullmatch(before.name)
        if m:
            compiler,level=m.groups()
            after=source/f'after_{compiler}_{level}.ll'
            if not after.is_file(): raise PatchIRError(f'missing paired file: {after}')
            pairs.append((before,after,compiler,level))
    if not pairs: raise PatchIRError('no matching before_COMPILER_oN.ll pairs')
    # Resolve all intended case directories before writing any result.
    for _,_,compiler,level in pairs:
        for directory in (output/f'{compiler}-{level}',output/f'{compiler}-{level}-self'):
            if directory.resolve()!=directory:
                raise PatchIRError('case output directories must not be symlinks')
    # An input symlink may escape source and alias a different case's output.
    inputs=[p for before,after,_,_ in pairs for p in (before,after)]
    inputs.extend(source/name for name in ('.compile_manifest.json','compile_manifest.json')
                  if (source/name).exists())
    for path in inputs:
        resolved=path.resolve()
        if resolved==output or output in resolved.parents:
            raise PatchIRError('all resolved dataset inputs must be outside the output tree')
    tc.check();output.mkdir(parents=True,exist_ok=True)
    manifest=None
    for name in ('.compile_manifest.json','compile_manifest.json'):
        if (source/name).is_file():
            manifest=json.loads((source/name).read_text());break
    report={'scope':'same compiler and same optimization level only',
            'pairing_basis':'matching filename tags; compiler versions from manifest when available',
            'source':str(source),'compile_manifest':manifest,'pairs':[],
            'information_loss_candidates':[],
            'semantic_equivalence_proved':False,'execution':'not performed on dataset programs'}
    for before,after,compiler,level in pairs:
        case=f'{compiler}-{level}';d=output/case
        try:
            metrics=compare(tc,before,after,d)
            control=compare(tc,before,before,output/f'{case}-self')
            ba=json.loads((d/'before.pir.json').read_text())
            aa=json.loads((d/'after.unaligned.pir.json').read_text())
            with tempfile.TemporaryDirectory(dir=output) as td:
                repeated=Path(td)/'repeated.pir'
                normalize(tc,after,repeated)
                deterministic=repeated.read_bytes()==(d/'after.unaligned.pir').read_bytes()
            counts=lambda a:{'instructions':sum(len(b['instructions']) for f in a['functions'] for b in f['regions']),
                             'regions':sum(len(f['regions']) for f in a['functions'])}
            row={**metrics,'id':case,'compiler':compiler,'optimization':level.upper(),
                 'same_build':True,'status':'ok','self_diff_lines':control['patchir_diff_lines'],
                 'repeat_deterministic':deterministic,
                 'sha256':{'before':hashlib.sha256(before.read_bytes()).hexdigest(),
                           'after':hashlib.sha256(after.read_bytes()).hexdigest()},
                 'input_before':ba['input_observations'],'input_after':aa['input_observations'],
                 'normalized_before':counts(ba),'normalized_after':counts(aa)}
            if baseline:
                path=Path(baseline)/case/'metrics.json'
                if not path.exists():
                    path=Path(baseline)/level.upper()/'metrics.json'
                if path.exists(): row['previous_patchir_diff_lines']=json.loads(path.read_text())['patchir_diff_lines']
            observations=[ba['input_observations'],aa['input_observations']]
            if metrics['equal'] and all(o['function_count']>0 and len(o['constant_return_only'])==o['function_count'] for o in observations):
                report['information_loss_candidates'].append(case)
                row['diagnostic']='Both input modules already contain only constant-return functions. Source patch information may be absent; zero Diff is not evidence of successful patch recovery.'
            if control['patchir_diff_lines'] or not deterministic:
                row['status']='error';row['error']='determinism or identical-input control failed'
            report['pairs'].append(row)
        except (PatchIRError,OSError,ValueError) as e:
            report['pairs'].append({'id':case,'status':'error','error':str(e)})
    report['failures']=sum(r['status']!='ok' for r in report['pairs'])
    write_json(output/'report.json',report)
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path);p.add_argument('-o','--output',required=True,type=Path)
    p.add_argument('--plugin',type=Path,default=ROOT/'build/PatchIR.so')
    p.add_argument('--opt',default='opt');p.add_argument('--baseline',type=Path)
    a=p.parse_args()
    try:
        r=evaluate_dataset(a.source,a.output,Toolchain(a.plugin,a.opt),a.baseline)
    except (PatchIRError,OSError,ValueError) as e:
        print(f'patchir dataset: error: {e}',file=sys.stderr);return 1
    for row in r['pairs']:
        if row['status']=='ok':
            print(f"{row['id']}: LLVM={row['raw_diff_lines']}, PatchIR={row['patchir_diff_lines']}, self={row['self_diff_lines']}, deterministic={row['repeat_deterministic']}")
            if 'diagnostic' in row: print('  '+row['diagnostic'])
        else: print(f"{row['id']}: ERROR: {row['error']}")
    return 1 if r['failures'] else 0

if __name__=='__main__': sys.exit(main())
