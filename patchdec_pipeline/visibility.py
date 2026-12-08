"""Internal observability counters. Counts never reconstruct absent instructions."""
from collections import Counter
import re
from .common import changed,full_diff


def _null_assignments(source):
    from .source_diff import _parse
    root=_parse(source);data=source.encode();counts=Counter()
    def visit(n):
        if n.type=='assignment_expression':
            right=n.child_by_field_name('right')
            spelling=data[right.start_byte:right.end_byte].decode() if right else ''
            # Bare integer zero is deliberately not inferred to be a pointer.
            text=re.sub(r'\s+','',spelling)
            if text in ('NULL','nullptr') or re.fullmatch(r'\(*\(void\*\)0\)*',text):
                counts[re.sub(r'\s+','',data[n.start_byte:n.end_byte].decode())]+=1
        for child in n.named_children:visit(child)
    visit(root);return counts


def _stores(text):return len(re.findall(r'\bstore\s+(?:(?:atomic|volatile)\s+)*ptr(?:\s+addrspace\(\d+\))?\s+null\b',text))


def visibility(row,result):
    q={'protocol':'observability-counts-v1','statement_level_attribution':'not_proven',
       'scope':'exact model text differences and aggregate null-store counts; no semantic equivalence or source-to-machine attribution'}
    q['assembly_input_changed']=row['assembly_normalized_before']!=row['assembly_normalized_after']
    q['patchir_input_changed']=result['patchir_before']!=result['patchir_after']
    q['source_changed']=row['source_canonical_before']!=row['source_canonical_after']
    q['source_parse_error']=None
    try:
        a,b=(_null_assignments(row['source_canonical_'+s]) for s in ('before','after'))
        q['source_null_assignment_candidates_added']=sum((b-a).values())
        q['source_null_assignment_candidates_removed']=sum((a-b).values())
    except (ImportError,ValueError,UnicodeError) as e:
        q['source_null_assignment_candidates_added']=None;q['source_null_assignment_candidates_removed']=None
        q['source_parse_error']=str(e)
    for name,key in [('compiler_ir','llvm_ir_normalized'),('patchir','patchir')]:
        source=row if name=='compiler_ir' else result
        counts={s:_stores(source[key+'_'+s]) if key+'_'+s in source else None for s in ('before','after')}
        q[name+'_null_stores']=counts
        q[name+'_null_store_delta']=counts['after']-counts['before'] if all(v is not None for v in counts.values()) else None
    a,b=q['compiler_ir_null_store_delta'],q['patchir_null_store_delta']
    q['ir_pipeline_null_store_delta_reduction']=max(0,a-b) if a is not None and b is not None else None
    q['source_changes_without_patchir_text_change']=q['source_changed'] and not q['patchir_input_changed']
    q['category']=('asm_visible' if q['assembly_input_changed'] else 'asm_identical')+'_'+('patchir_visible' if q['patchir_input_changed'] else 'patchir_identical')
    return q
