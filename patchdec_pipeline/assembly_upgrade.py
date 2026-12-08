"""Revalidate binary projections without changing cached source/PatchIR identities."""
import copy
import json
from pathlib import Path
import re
import subprocess
import sys
from .common import VERSION, SIDES, file_sha, roundtrip

VENDOR=Path(__file__).resolve().parents[1]/'scripts/patchdec_v323'
if str(VENDOR) not in sys.path:sys.path.insert(0,str(VENDOR))

ASSEMBLY_FLAGS={
 'instruction_or_relocation_difference','data_only_change_not_in_input',
 'identical_instructions_unresolved_section_data','no_instruction_or_relocation_difference',
 'identical_model_input_sides','identical_input_conflicting_labels','identical_input_cross_split','binary_unresolved_direct_branch',
 'binary_unresolved_direct_function_relocation','source_binary_symbol_mapping_conflict',
}
STRUCTURAL_CHECKS=('instruction_bytes_equal','instruction_order_equal','local_labels_equal',
                   'data_equal','function_slots_only','reversible')


def render_views(before,after,mapping):
    from patchdec_assembly import render_pair, ASSEMBLY_PROTOCOL
    import function_only as fo
    raw_a,a,qa=render_pair(before,mapping);raw_b,b,qb=render_pair(after,mapping)
    for q in (qa,qb):
        if any(not q.get(k) for k in STRUCTURAL_CHECKS):raise ValueError('assembly structural validation failed')
    obs,evidence=fo.observability(before,after)
    return raw_a,raw_b,a,b,{'before':qa,'after':qb},obs,evidence


def visible_initializer_changes(changes,projection):
    """Only waive an old initializer gate when both sides fully expose its bytes."""
    if not changes:return True
    for side in SIDES:
        q=projection[side]
        if not q.get('data_payload_in_input') or q.get('data_reference_failures'):return False
        names=set(q.get('data_symbols_complete',[]))
        if not all(c['name'] in names for c in changes):return False
    return True


def _compiler18(row):
    version=row.get('compiler_version','')
    if row.get('compiler','clang')!='clang' or not re.search(r'\bclang version 18\.',version,re.I):
        raise ValueError('Clang 18 compilation provenance is required')
    recorded=row.get('metadata',{}).get('tool_versions',{}).get('clang',version)
    if not re.search(r'\bclang version 18\.',recorded,re.I):raise ValueError('Clang 18 toolchain provenance mismatch')


def _context_store(row,side,explicit):
    if explicit:return Path(explicit)
    obj=Path(row['metadata']['object_'+side]).resolve()
    for parent in obj.parents:
        p=parent/'cache/contexts_v31'
        if p.is_dir():return p
    raise ValueError('captured compiler context missing; specify context_store')


def reextract_row(row,assembly_format='compact',assembly_data_mode='referenced-constants',
                  opt='opt-18',objdump='llvm-objdump-18',timeout=300,max_module_mb=64,context_store=None):
    _compiler18(row)
    from patchdec_assembly import extract_function, ASSEMBLY_PROTOCOL
    import patchdec_context_v31 as capture
    import function_only as fo
    from patchir.toolchain import run
    for executable in (opt,objdump):
        text=run([executable,'--version'],timeout=timeout).stdout
        if not re.search(r'\bversion 18\.',text,re.I):raise ValueError('LLVM 18 tools are required')
    out=copy.deepcopy(row);q=out['normalization_quality']
    if q.get('ast_binding_validation')!='passed' or any(q.get('canonical_validation',{}).get(s)!='whole_module_ir_equal' for s in SIDES):
        raise ValueError('cached source normalization lacks complete-module verification')
    for prefix in ('source_canonical','llvm_ir_normalized'):
        roundtrip(row[prefix+'_diff'],row[prefix+'_before'],row[prefix+'_after'])
    sides=[];captured={}
    for side in SIDES:
        module=Path(row['metadata']['module_ir_'+side]);obj=Path(row['metadata']['object_'+side])
        if not module.is_file() or not obj.is_file():raise ValueError('complete LLVM IR or ELF missing: '+side)
        if module.stat().st_size>max_module_mb*1024*1024:raise ValueError('module size limit')
        expected=row['normalization_context_used'][side]['ir_sha256']
        if capture.stable_file_sha(module)!=expected:raise ValueError('historical LLVM IR hash mismatch: '+side)
        if capture.stable_file_sha(obj)!=row['binary_symbol_mapping']['object_sha256'][side]:
            raise ValueError('historical ELF hash mismatch: '+side)
        store=_context_store(row,side,context_store)
        rec=capture.load_side(store,row,side,verify_ir=True)
        if not re.search(r'\bclang version 18\.',rec['clang_version'],re.I):raise ValueError('Clang 18 capture required')
        if rec['ir_sha256']!=expected or rec['command_id']!=row['normalization_context_used'][side]['command_id']:
            raise ValueError('captured context identity mismatch')
        hashes=[rec[k] for k in ('preprocessed_sha256','plain_sha256','macro_trace_sha256','macro_index_sha256','source_sha256')]
        hashes.extend(x['sha256'] for x in rec['dependencies'])
        for h in set(hashes):capture.get(store,h)
        run([opt,'-passes=verify','-disable-output',module],timeout=timeout)
        sides.append(extract_function(obj,row['function_name'],objdump,timeout,max_module_mb*1024*1024,
                                      assembly_format,assembly_data_mode))
        captured[side]={'store':str(store),'command_id':rec['command_id'],'ir_sha256':expected,'elf_sha256':sides[-1].object_sha256}
    mapping=row['function_symbol_mapping']
    if mapping.get(row['function_name'])!='func0':raise ValueError('cached target mapping differs')
    visible=set().union(*(set(fo.evidence(s)['refs']) for s in sides))|{row['function_name']}
    if not visible<=set(mapping):raise ValueError('new binary function evidence is absent from cached source mapping; rerun source normalization')
    raw_a,raw_b,a,b,projection,obs,obs_detail=render_views(*sides,mapping)
    old_flags=list(q.get('flags',[]))+list(q.get('export_flags',[]))
    # Re-evaluate old input conflicts against the new actual model strings globally.
    flags=[f for f in old_flags if f not in ASSEMBLY_FLAGS and not f.startswith(('input_conflict','same_input','asm_input'))]
    if 'external_data_initializer_change' in flags and visible_initializer_changes(q.get('dependency_analysis',{}).get('external_data_initializer_changes',[]),projection):
        flags=[f for f in flags if f!='external_data_initializer_change']
    if obs!='instruction_or_relocation_difference':flags.append(obs)
    if a==b:flags.append('identical_model_input_sides')
    if any(s.quality['unresolved_branch_targets'] for s in sides):flags.append('binary_unresolved_direct_branch')
    if any(fo.unresolved_direct_relocation(s) for s in sides):flags.append('binary_unresolved_direct_function_relocation')
    # Frozen source identities must still agree with every function slot used by ASM.
    for side in SIDES:
        aliases={x['original']:x['normalized'] for x in row['identifier_mapping'][side]['context_aliases'] if x['kind']=='func'}
        for name in visible-{row['function_name']}:
            if name in aliases and aliases[name]!=mapping[name]:raise ValueError('source/binary function alias mismatch: '+name)
    q.update(flags=sorted(set(flags)),export_flags=[],training_eligible=not flags,
             assembly_mode='function-only',assembly_format=assembly_format,assembly_data_mode=assembly_data_mode,
             assembly_protocol=ASSEMBLY_PROTOCOL,binary_observability=obs,binary_observability_evidence=obs_detail,
             binary_resolved_data_refs=sum(v.get('data_references_resolved',0) for v in projection.values()))
    q['binary_validation']={**{s:sides[i].quality for i,s in enumerate(SIDES)},
        'projection':projection,'symbol_mapping_collision':0,'binary_observability_rechecked':True,
        'source_binary_symbol_agreement':{'conflicts':[]},'migration_capture_verification':captured}
    out.update(normalization_version=VERSION,assembly_protocol=ASSEMBLY_PROTOCOL,
               assembly_raw_before=raw_a,assembly_raw_after=raw_b,
               assembly_normalized_before=a,assembly_normalized_after=b)
    # Preserve full structured binary evidence outside the training whitelist.
    from patchdec_assembly.core import model
    out['assembly_records']={s:model(sides[i]) for i,s in enumerate(SIDES)}
    for key in ('assembly_diff','assembly_normalized_diff'):out.pop(key,None)
    return out
