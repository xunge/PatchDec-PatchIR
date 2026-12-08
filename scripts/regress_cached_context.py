#!/usr/bin/env python3
"""Re-run matching against a frozen pre-change cached-IR baseline; no compilation."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from patchdec_pipeline.common import full_diff, roundtrip, changed, project_symbols, file_sha
from patchdec_pipeline.assembly_upgrade import reextract_row
from patchdec_pipeline.source_diff import source_diff_details
from patchir.comparison import compare
from patchir.toolchain import Toolchain
from patchir.presentation import main_function, model_function_text
from patchir.control_context import ControlContext


def run(baseline,out,opt,plugin,objdump):
    baseline=Path(baseline);out=Path(out);out.mkdir(parents=True,exist_ok=False)
    rows=json.loads((baseline/'index.json').read_text());report=[]
    tc=Toolchain(Path(plugin),opt);tc.check()
    for item in rows:
        r=item['row'];sid=r['sample_id'];name=r['function_name'];directory=out/sid
        # Original complete modules, ELF and compiler contexts must still match.
        verified=reextract_row(r,opt=opt,objdump=objdump)
        compare(tc,r['metadata']['module_ir_before'],r['metadata']['module_ir_after'],directory,function=name)
        read=lambda filename:json.loads((directory/filename).read_text())
        old=main_function(read('before.pir.json'),name)
        new=main_function(read('after.unaligned.pir.json'),name)
        aligned=main_function(read('after.pir.json'),name)
        evidence=read('alignment.json');mapping=evidence['maps'][name]
        # Instruction renaming/layout must preserve the executable graph.
        nodes=lambda f:[n for b in f['regions'] for n in b['instructions']]
        assert Counter(n['opcode'] for n in nodes(new))==Counter(n['opcode'] for n in nodes(aligned))
        defs={n['name']:n for n in nodes(aligned) if n['name']}
        refs={x['ref']:'%'+mapping[x['name']] for x in new['arguments']+new['regions']+[n for n in nodes(new) if n['name']]}
        for n in nodes(new):
            if n['opcode']=='phi':
                target=defs[mapping[n['name']]]
                assert Counter((refs.get(p['value']['text'],p['value']['text']),refs[p['block']['text']]) for p in n['phi_incoming'])==Counter((p['value']['text'],p['block']['text']) for p in target['phi_incoming'])
        x,y=project_symbols(model_function_text(old),model_function_text(aligned),verified)[:2]
        patch=full_diff(x,y);roundtrip(patch,x,y)
        source_patch,source_quality=source_diff_details(r['source_canonical_before'],r['source_canonical_after'])
        roundtrip(source_patch,r['source_canonical_before'],r['source_canonical_after'])
        context=ControlContext(old['regions'],new['regions'])
        checks={}
        if name=='parse_object' and r['optimization']=='O1':
            join=lambda f:next(b for b in f['regions'] if [n['type'] for n in b['instructions'] if n['opcode']=='phi']==['ptr','ptr','i32' if f is old else 'i1'])
            a,b=join(old),join(new)
            checks['phi_join_identity']=mapping[b['name']]==a['name']
            checks['two_pointer_phi_identities']=all(mapping[q['name']]==p['name'] for p,q in zip(a['instructions'][:2],b['instructions'][:2]))
            checks['changed_state_type_new_identity']=mapping[b['instructions'][2]['name']].startswith('new_')
            call=lambda f,callee:next(b for b in f['regions'] if any(n['opcode']=='call' and n['operand_refs'][-1]['text']=='@'+callee for n in b['instructions']))
            ab={b['name']:b for b in old['regions']}
            guard=next(ab[s] for s in call(old,'parse_value')['successors'] if ab[s]['instructions'][0]['opcode']=='load')
            before_string=next(b for b in new['regions'] if call(new,'parse_string')['name'] in b['successors'] and any(n['opcode']=='load' and n['type']=='ptr' for n in b['instructions']))
            checks['repeated_guard_context']=mapping[before_string['name']]!=guard['name']
        checks['no_call_phase_reversed_block_matches']=all(context.compatible(i,j) for j,b in enumerate(new['regions']) for i,a in enumerate(old['regions']) if mapping[b['name']]==a['name'])
        assert all(checks.values()),checks
        quality=read('alignment.json')['quality'][name]
        baseline_quality=item['quality']
        row={'sample_id':sid,'function':name,'optimization':r['optimization'],
             'old_patchir_changed_lines':baseline_quality['model_changed_lines']['selected'],
             'new_patchir_changed_lines':quality['model_changed_lines']['selected'],
             'projected_patchir_changed_lines':changed(patch),
             'old_ssa_matched':baseline_quality['named_instructions']-baseline_quality['unmatched_instructions'],
             'new_ssa_matched':quality['matched_ssa_values'],'ssa_total':quality['named_instructions'],
             'old_ssa_retention_rate':1-baseline_quality['unmatched_instruction_ratio'],
             'new_ssa_retention_rate':quality['ssa_identity_retention_rate'],
             'old_matched_blocks':baseline_quality['regions']-baseline_quality['unmatched_regions'],
             'new_matched_blocks':quality['matched_regions'],'blocks_total':quality['regions'],
             'source_old_changed_lines':changed(r['source_canonical_diff']),
             'source_new_changed_lines':changed(source_patch),'source_diff_quality':source_quality,
             'structural_checks':checks,'llvm_verifier':True,'diff_bidirectional_roundtrip':True,
             'original_modules_sha256':{s:file_sha(r['metadata']['module_ir_'+s]) for s in ('before','after')},
             'unchanged_current_assembly':all(r[k]==verified[k] for k in ('assembly_raw_before','assembly_raw_after','assembly_normalized_before','assembly_normalized_after')) if r.get('assembly_protocol') else None}
        report.append(row)
        (directory/'source.diff').write_text(source_patch)
        (directory/'patchir.model.diff').write_text(patch)
        print(name,r['optimization'],row['old_patchir_changed_lines'],'->',row['new_patchir_changed_lines'],flush=True)
    result={'cases':report,'scope':'coverage is not matching accuracy; structural assertions inspect known roles, LLVM verifier is not equivalence proof; all historical modules reused, no Clang compilation',
            'passed':len(report)}
    (out/'report.json').write_text(json.dumps(result,indent=2)+'\n')
    lines=['# Cached context regression','','| Function | Opt | PIR changed lines old → new | SSA matched old → new / total | Blocks old → new / total |','|---|---|---:|---:|---:|']
    lines.extend(f"| {r['function']} | {r['optimization']} | {r['old_patchir_changed_lines']} → {r['new_patchir_changed_lines']} | {r['old_ssa_matched']} → {r['new_ssa_matched']} / {r['ssa_total']} | {r['old_matched_blocks']} → {r['new_matched_blocks']} / {r['blocks_total']} |" for r in report)
    lines+=['',result['scope'],'','All cases: native LLVM18 verifier and source/PatchIR bidirectional reconstruction passed.']
    (out/'report.md').write_text('\n'.join(lines)+'\n')
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline',required=True);p.add_argument('--out',required=True)
    p.add_argument('--opt',default='opt-18');p.add_argument('--plugin',default=str(Path(__file__).resolve().parents[1]/'build/PatchIR.so'));p.add_argument('--objdump',default='llvm-objdump-18')
    a=p.parse_args();run(a.baseline,a.out,a.opt,a.plugin,a.objdump)
if __name__=='__main__':main()
