# Batched Clang 18 training dataset

User-approved design: discover configured local repositories, deterministically group five per batch,
run up to nine batch coordinators, isolate all mutable workspaces/caches, and preserve project splits.
Use LLVM/Clang/libclang/formatter 18 throughout. Freeze project refs and record input/code/tool hashes
for resume. No dataset generation during implementation; only controlled tests and preflight.

Each batch mines, builds, exports raw records, validates capture, normalizes source/ASM, and augments
with PatchIR. Merge original normalized inputs and existing augmentation results into a fresh global
index; apply all global source/ASM and task-input conflict rules before exporting strict common rows.
Do not duplicate LLVM work during merging. Only train/validation/test JSONL and manifest are published.
The 12 content fields comprise two original source functions, two canonical normalized source functions,
their full-context diff, two original function disassemblies, two function-symbol-normalized assemblies,
and PatchIR before/after/diff. Four identity fields are retained. Canonical normalization keeps existing
semantics (more than variable renaming). Intermediate artifacts/logs remain under work-root.

Approaches: per-batch dataset concatenation was rejected because it misses global leakage/conflicts;
a shared mutable workspace was rejected because of DB/build collisions. Selected: isolated batches
plus one global index and minimal publish. Progress is an optional JSONL event protocol, rendered by
one parent; commit, compile-workspace, variant, normalization, PatchIR and global stages have separate
real counters. No fabricated overall work percentage. Resume checks run identity and finished-stage
artifacts. Failed batches prevent publication and remain resumable. Failures within a batch are counted
and reported; zero accepted samples must fail visibly.
