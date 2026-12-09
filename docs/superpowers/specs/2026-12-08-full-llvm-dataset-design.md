# Complete LLVM dataset

User approved an independent dataset entry point retaining exactly 15 fields: sample_id,
project, patch_id, optimization, source_before, source_after, source_normalized_before,
source_normalized_after, source_normalized_diff, assembly_raw_before, assembly_raw_after,
assembly_normalized_before, assembly_normalized_after, llvm_ir_before, llvm_ir_after.

Reuse isolated LLVM18 historical build/capture, source/ASM normalization and global source/ASM
conflict gates. Skip PatchIR generation, plugin loading and PatchIR eligibility entirely.
Read complete original module files using captured SHA-256; decode UTF-8 without newline
normalization and never strip, rename, truncate, simplify or reconstruct IR. Verify exactly
those bytes using opt-18 -passes=verify -disable-output. Reject invalid/missing/mismatched
modules with recorded reasons; zero accepted samples fails. Preserve project split assignments,
checkpoint identity and atomic output publication. Output train/validation/test JSONL plus manifest.

Approaches: replacing existing exports would disrupt PatchIR workflows; exporting existing
function IR fields would lose module context. Selected: separate script backed by a shared
batch runner and a complete-module publisher. The original compile optimization is preserved
(O0/O1/O2/O3); complete does not mean recompiled at O0 or restored debug metadata.
