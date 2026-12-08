"""Whole-module normalization, alignment and diff artifacts."""
from pathlib import Path
import hashlib
import json
import shutil
import tempfile
import time
from .errors import PatchIRError
from .toolchain import run, normalize
from .artifacts import write_json, publish
from .align import align, region_layout
from .metrics import measure, changed_lines
from .presentation import functions_view
from .alignment_quality import assess


def diff(a,b):
    """Standard unified patch with complete function and module context.

    Count lines rather than choosing an arbitrary large context limit. Keeping
    the whole module also covers context-only edits and multiline LLVM syntax
    without guessing function boundaries. Equal inputs still produce no patch.
    """
    def lines(path):
        with Path(path).open() as stream:
            return sum(1 for _ in stream)
    context=max(lines(a),lines(b),1)
    return run(['diff',f'--unified={context}','--label','before','--label','after',a,b],
               allowed=(0,1)).stdout



def compare(tc, before, after, directory, label='unknown', raw=False, function=None):
    before,after,directory=map(lambda p:Path(p).resolve(),(before,after,directory))
    if label not in ('unknown','equivalent','different'):
        raise PatchIRError('label must be unknown, equivalent or different')
    # Avoid overwriting source files, including sources elsewhere in output tree.
    if any(p == directory or directory in p.parents for p in (before,after)):
        raise PatchIRError('inputs must be outside the output directory')
    directory.mkdir(parents=True,exist_ok=True)
    # Stage the entire pair; publication preflights targets and rolls back errors.
    with tempfile.TemporaryDirectory(prefix='.pair-',dir=directory) as td:
        d=Path(td)
        a=normalize(tc,before,d/'before.pir',raw)
        b=normalize(tc,after,d/'after.unaligned.pir',raw)
        def scope(data):
            if function is None: return data
            fs=[f for f in data['functions'] if f['name']==function]
            if len(fs)!=1: raise PatchIRError('target function missing or ambiguous: '+function)
            return {**data,'functions':fs}
        aa,bb=scope(a['analysis']),scope(b['analysis'])
        started=time.perf_counter()
        mapping,evidence,layout={},[],{}
        pair_identical=(d/'before.pir').read_bytes()==(d/'after.unaligned.pir').read_bytes()
        applied={}
        if not pair_identical:
            mapping,evidence=align(aa,bb)
            layout=region_layout(aa,bb,mapping)
            layout={f:[{v:k for k,v in mapping[f].items()}[n] for n in order]
                        for f,order in layout.items()}
            # Match keys use escaped LLVM references; targets are raw names.
            targets={}
            for f in aa['functions']:
                values=f['arguments']+f['regions']+[n for bb in f['regions'] for n in bb['instructions'] if n['name']]
                targets[f['name']]={v['name']:v['raw_name'] for v in values if v['named']}
            applied={f:{} for f in mapping}
            for f,m in mapping.items():
                used=set()
                for key,value in sorted(m.items(),key=lambda item:(item[1] not in targets[f],item[0])):
                    target=targets[f].get(value,value)
                    while target in used: target='new_'+target
                    applied[f][key]=target;used.add(target)
            aligned=tc.transform(d/'after.unaligned.pir',d/'after.pir',d/'after.pir.json',
                                 'patchir-rename',{'schema_version':3,'names':applied,'region_order':layout,'sort_phi':True})
        else:
            shutil.copy2(d/'after.unaligned.pir',d/'after.pir')
            shutil.copy2(d/'after.unaligned.pir.json',d/'after.pir.json')
            aligned={'seconds':0,'stderr':'','analysis':b['analysis']}
        # Keep names-only as a safe alternative to block reordering. Names and
        # every executable instruction/edge are identical in both candidates.
        original_order={f['name']:[bb['name'] for bb in f['regions']]
                        for f in bb['functions'] if f['name'] in mapping}
        if layout != original_order:
            named=tc.transform(d/'after.unaligned.pir',d/'after.names.pir',d/'after.names.pir.json',
                               'patchir-rename',{'schema_version':3,'names':applied,
                                                'region_order':original_order,'sort_phi':True})
        else:
            named=aligned
            shutil.copy2(d/'after.pir',d/'after.names.pir')
            shutil.copy2(d/'after.pir.json',d/'after.names.pir.json')
        shutil.copy2(d/'after.pir',d/'after.layout.pir')
        shutil.copy2(d/'after.pir.json',d/'after.layout.pir.json')
        with tempfile.TemporaryDirectory(prefix='.cost-',dir=d) as cd:
            ca,cb=Path(cd)/'before',Path(cd)/'after'
            def cost(left,right):
                if left==right: return 0
                ca.write_text(left);cb.write_text(right)
                return changed_lines(diff(ca,cb))
            quality,use_names=assess(aa,bb,scope(named['analysis']),
                                     scope(aligned['analysis']),mapping,evidence,cost)
        if use_names:
            layout.update({f:original_order[f] for f in use_names if f in original_order})
            if layout==original_order:
                shutil.copy2(d/'after.names.pir',d/'after.pir')
                shutil.copy2(d/'after.names.pir.json',d/'after.pir.json')
                aligned=named
            else:
                aligned=tc.transform(d/'after.unaligned.pir',d/'after.pir',d/'after.pir.json',
                                     'patchir-rename',{'schema_version':3,'names':applied,
                                                      'region_order':layout,'sort_phi':True})
        alignment_time=time.perf_counter()-started
        write_json(d/'alignment.json',{'maps':mapping,'region_order':layout,'evidence':evidence,
                   'names_applied':not pair_identical,'layout_applied':not pair_identical,
                   'identical_inputs_noop':pair_identical,'applied_native_names':applied,
                   'quality':quality,'equivalence_proof':False})
        write_json(d/'run.json',{'raw_compatibility_mode':raw,
            'alignment_scope':function or 'all-functions',
            'projection_applied':False,'verification':'LLVM verifier, not equivalence',
            'input_sha256':{side:hashlib.sha256(path.read_bytes()).hexdigest() for side,path in [('before',before),('after',after)]},
            'opt_version':run([tc.opt,'--version'],timeout=tc.timeout).stdout.splitlines()[0],
            'plugin_sha256':hashlib.sha256(tc.plugin.read_bytes()).hexdigest()})
        rd,pd=diff(before,after),diff(d/'before.pir',d/'after.pir')
        (d/'llvm.diff').write_text(rd); (d/'patch.diff').write_text(pd)
        ud=diff(d/'before.pir',d/'after.unaligned.pir')
        (d/'unaligned.diff').write_text(ud)
        for version in ('before','after'):
            (d/(version+'.functions.txt')).write_text(functions_view((d/(version+'.pir')).read_text()))
        (d/'functions.diff').write_text(diff(d/'before.functions.txt',d/'after.functions.txt'))
        metrics=measure(rd,pd,label)
        metrics['unaligned_patchir_diff_lines']=changed_lines(ud)
        metrics['model_alignment']={
            'functions':len(quality),
            'regressed_functions':sum(q['regressed'] is True for q in quality.values()),
            'model_cost_unavailable_functions':sum(not q['model_cost_available'] for q in quality.values()),
            'changed_lines':{key:sum(q['model_changed_lines'][key] for q in quality.values() if q['model_cost_available'])
                             for key in ('unaligned','names_only','aligned','selected')}}
        metrics.update(normalization_seconds=a['seconds']+b['seconds'],
                       alignment_seconds=alignment_time,
                       unsupported_normalization=any(x['analysis'].get('unsupported_normalization') for x in (a,b)) or any(
                           'unreachable region' in s for x in (a,b) for s in x['analysis']['diagnostics']))
        write_json(d/'metrics.json',metrics)
        write_json(d/'diagnostics.json',{'before':a['analysis']['diagnostics'],
                                       'after':b['analysis']['diagnostics'],
                                       'logs':[a['stderr'],b['stderr'],aligned['stderr']]})
        publish((f,directory/f.name) for f in d.iterdir())
    return metrics

