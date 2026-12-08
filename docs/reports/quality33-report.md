# Actual training sample regression

| Function | Opt | C diff old → new | Line candidate | PIR old → new | Both reconstructions |
|---|---|---:|---:|---:|---|
| cJSON_Delete | O0 | 6 → 2 | 2 | 4 → 4 | pass |
| cJSON_Duplicate_rec | O1 | 2 → 2 | 2 | 13 → 13 | pass |
| cJSON_DetachItemViaPointer | O0 | 3 → 3 | 3 | 10 → 10 | pass |
| decode_array_index_from_pointer | O3 | 2 → 2 | 2 | 29 → 21 | pass |
| cJSON_DetachItemViaPointer | O1 | 3 → 3 | 3 | 26 → 26 | pass |
| cJSON_DetachItemViaPointer | O0 | 4 → 4 | 4 | 10 → 10 | pass |
| print | O0 | 9 → 3 | 3 | 2 → 2 | pass |
| cJSON_DetachItemViaPointer | O3 | 3 → 3 | 3 | 41 → 41 | pass |
| parse_object | O3 | 3 → 3 | 3 | 14 → 14 | pass |
| cJSON_DetachItemViaPointer | O2 | 3 → 3 | 3 | 41 → 41 | pass |
| cJSON_Duplicate_rec | O2 | 2 → 2 | 2 | 11 → 11 | pass |
| parse_object | O1 | 3 → 3 | 3 | 53 → 53 | pass |
| cJSON_SetValuestring | O0 | 15 → 9 | 9 | 14 → 14 | pass |
| cJSON_Delete | O2 | 6 → 2 | 2 | 8 → 8 | pass |
| decode_array_index_from_pointer | O0 | 2 → 2 | 2 | 3 → 3 | pass |
| cJSON_Duplicate_rec | O0 | 2 → 2 | 2 | 21 → 21 | pass |
| cJSON_Duplicate_rec | O3 | 2 → 2 | 2 | 11 → 11 | pass |
| parse_number | O0 | 75 → 29 | 29 | 120 → 120 | pass |
| cJSON_SetValuestring | O1 | 15 → 9 | 9 | 9 → 9 | pass |
| cJSON_SetValuestring | O2 | 15 → 9 | 9 | 9 → 9 | pass |
| cJSON_PrintBuffered | O1 | 1 → 1 | 1 | 1 → 1 | pass |
| cJSON_DetachItemViaPointer | O2 | 4 → 4 | 4 | 37 → 37 | pass |
| cJSON_PrintBuffered | O0 | 1 → 1 | 1 | 1 → 1 | pass |
| parse_object | O0 | 3 → 3 | 3 | 21 → 21 | pass |
| cJSON_Delete | O1 | 6 → 2 | 2 | 8 → 8 | pass |
| cJSON_Delete | O3 | 6 → 2 | 2 | 8 → 8 | pass |
| cJSON_DetachItemViaPointer | O1 | 4 → 4 | 4 | 30 → 30 | pass |
| cJSON_SetValuestring | O3 | 15 → 9 | 9 | 9 → 9 | pass |
| decode_array_index_from_pointer | O2 | 2 → 2 | 2 | 16 → 12 | pass |
| print | O1 | 9 → 3 | 3 | 6 → 6 | pass |
| parse_object | O2 | 3 → 3 | 3 | 14 → 14 | pass |
| decode_array_index_from_pointer | O1 | 2 → 2 | 2 | 24 → 20 | pass |
| cJSON_DetachItemViaPointer | O3 | 4 → 4 | 4 | 37 → 37 | pass |

{
  "samples": 33,
  "patch_ids": 10,
  "target_functions": 9,
  "optimizations": {
    "O0": 10,
    "O1": 9,
    "O3": 7,
    "O2": 7
  },
  "totals": {
    "raw_source_changed_lines": 157,
    "c_diff_old": 235,
    "c_diff_new": 137,
    "c_line_baseline": 137,
    "patchir_diff_old": 661,
    "patchir_diff_new": 645
  },
  "unique_asm_inputs": 28,
  "unique_patchir_inputs_before": 27,
  "unique_patchir_inputs_after": 27,
  "raw_endpoint_cross_split": 0,
  "patch_cross_split": 0,
  "visibility_categories": {
    "asm_visible_patchir_visible": 33
  },
  "source_assignments_with_reduced_null_store_delta": [
    "47ab66b2979eade1dce56baa449f8f05efaf402bfd280e9dbeebbd996e1a6361",
    "5ad49f17d13bf3fe2e837741419ca84b372f3cbde466c58e764cf26a3100a9d1"
  ],
  "all_bidirectional_roundtrips": true,
  "all_source_assembly_unchanged": true
}

Verifier and matched identity are not semantic equivalence; null-store deltas are aggregate evidence, no statement-level attribution; native artifacts verified by refresh/audit, cached eligible PIR reused where permitted
