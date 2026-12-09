# Complete LLVM Dataset Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Independent generation of exact 15-field records with complete executable LLVM modules.
**Architecture:** Reuse batch generation through an internal profile; bypass PatchIR and globally
index normalized inputs before a standalone full-module publisher validates and exports records.
**Tech Stack:** Python, SQLite, LLVM/Clang 18, existing PatchDec capture and normalization.
**Spec:** docs/superpowers/specs/2026-12-08-full-llvm-dataset-design.md

## Global Constraints
- Preserve all existing uncommitted work and the existing PatchIR entry point.
- Export exact captured module bytes, verify SHA-256 and LLVM validity, never simplify.
- Keep project split and source/ASM conflict gates; no PatchIR dependency or filtering.

## Review Focus
- Truncated upstream function IR must never be used as module input.
- Missing, changed, invalid modules are rejected and counted, including all-invalid runs.
- Cross-batch source/ASM conflicts remain blocked.
- Resume/dry-run must use the new profile identity without loading a plugin.
- UTF-8/newline preservation survives JSONL and .ll roundtrip.

### Task 1: Full-module publisher
Files: patchdec_pipeline/llvm_dataset.py; integration_tests/test_llvm_dataset.py.
Interfaces: training_row(row, unit_root, opt, timeout, verified) -> dict;
publish_llvm(db, out, unit_root, opt, timeout, provenance) -> manifest;
audit_llvm(root, opt, timeout) -> report.
- [x] Write tests for exact fields/bytes, verifier rejection/hash mismatch/missing units,
  global conflicts, failed publication, audit corruption and LLVM roundtrip; run to see failure.
- [x] Implement module loading, validation, atomic publication and audit; run tests to pass.

### Task 2: Independent batch entry point
Files: patchdec_pipeline/generation.py; scripts/generate_llvm_dataset.py;
scripts/generate_all45_llvm.sh; docs/full-llvm-dataset.md.
Interfaces: generation.main(argv=None, llvm_only=False); old callers retain defaults.
- [x] Add parser/profile and real disposable Git batch generation/resume tests; observe failure.
- [x] Branch only plugin preflight, post-normalization batch return, global publish and resume audit.
- [x] Add all-project launcher and full generation/.ll export commands.
- [x] Run new and existing generation/integration tests, full suite, CLI help and all-project dry run.

Execution ruling: continue in the shared checkout on codex/full-llvm-dataset to retain the user's
existing working changes needed by the current pipeline; no automatic commits of unrelated work.

## Execution record
- Task 1: complete. Missing-module tests first failed, then passed with full-module publisher.
  Verified exact 15 fields, CRLF and metadata byte preservation, hash/missing/invalid module
  rejection, global conflict blocks, empty publication failure and corruption audit.
- Task 2: complete. Independent CLI, all45 launcher and documentation implemented. Real
  disposable two-project test generated eight O0–O3 samples, verified each module and both
  completed-output and rebuilt-output resume paths. All-project read-only preflight discovered
  45 projects in nine batches and no plugin requirement.
- Verification environment: bare pytest also traverses output/ historical repositories and
  fails collection on their optional dependencies. Explicit repository test directories initially
  lacked unversioned opt on PATH; rerun uses PATH=/usr/lib/llvm-18/bin:$PATH.
- Final verification: with LLVM18 tools on PATH, repository tests/integration_tests:
  263 passed, 2 skipped, 77 subtests passed. Existing generator's opt-in real batch test:
  13 passed. Independent reviewer: no critical/important findings; new LLVM tests 8 passed.
  bash syntax, git diff --check and final 45-project dry-run passed.
