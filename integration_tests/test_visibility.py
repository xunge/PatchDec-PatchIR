from patchdec_pipeline.common import full_diff

def test_source_assignments_and_actual_ir_store_delta_are_separate():
    from patchdec_pipeline.visibility import visibility
    before='void f(void) {\n}\n'
    after='void f(void) {\np = NULL;\nq = NULL;\nr = NULL;\n}\n'
    row={'source_canonical_before':before,'source_canonical_after':after,
         'assembly_normalized_before':'ret','assembly_normalized_after':'store;ret',
         'llvm_ir_normalized_before':'ret void','llvm_ir_normalized_after':'store ptr null\n'*3}
    result={'patchir_before':'ret void','patchir_after':'store ptr null\n'*2}
    q=visibility(row,result)
    assert q['source_null_assignment_candidates_added']==3
    assert q['compiler_ir_null_store_delta']==3
    assert q['patchir_null_store_delta']==2
    assert q['ir_pipeline_null_store_delta_reduction']==1
    assert q['assembly_input_changed'] and q['patchir_input_changed']
    assert q['statement_level_attribution']=='not_proven'

def test_invalid_source_has_unknown_source_counts_not_zero_proof():
    from patchdec_pipeline.visibility import visibility
    q=visibility({'source_canonical_before':'void (','source_canonical_after':'?','assembly_normalized_before':'ret','assembly_normalized_after':'ret'}, {'patchir_before':'ret','patchir_after':'ret'})
    assert q['source_null_assignment_candidates_added'] is None
    assert not q['assembly_input_changed'] and not q['patchir_input_changed']
    assert q['source_parse_error']

def test_atomic_and_volatile_null_stores_are_actual_stores_too():
    from patchdec_pipeline.visibility import _stores
    assert _stores('store volatile ptr null, ptr %p')==1
    assert _stores('store atomic ptr null, ptr %p release, align 8')==1
    assert _stores('store atomic volatile ptr null, ptr %p release, align 8')==1
    assert _stores('store ptr addrspace(1) null, ptr %p')==1
