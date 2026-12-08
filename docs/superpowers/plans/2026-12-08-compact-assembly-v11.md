# PatchDec–PatchIR 1.1 implementation plan

> Execute with TDD and bounded parallel agents owning separate files. User explicitly requested direct implementation.

**Goal:** Unified verified Intel assembly with model-visible ELF constants, retaining the16-field protocol and source/PatchIR core algorithms.
**Architecture:** Existing ELF parser produces one verified instruction stream; raw and normalized renderers share it. Source normalization integration changes only assembly projection/visibility/quality. Artifact migration reuses validated source/PatchIR outputs. Scheduler adds Rich and process-shared worker budgets.
**Tech stack:** Python, LLVM18, existing ELF decoder, Rich, SQLite.
**Spec:** ../specs/2026-12-08-compact-assembly-v11.md

## Constraints
- No full45 historical build. Only disposable ELF tests and bounded real cjson validation.
- Preserve Clang18 original compilation units/context and canonical source/PatchIR algorithms.
- Source protocol3.3.0, assembly protocol versioned, final minimal dataset v2. Exactly16 fields.
- Unresolved data/symbols remain explicit; no source/IR information enters ASM.
- No git metadata: edits in existing workspace; no worktree or commits.

## Tasks
- [x] Agent assembly_core_v11: unified Intel extraction/rendering, true ELF constants, structure/reversibility tests.
- [x] Agent scheduler_rich_v11: Rich/resource budgets, sample bounds/retry/resume CLI + tests.
- [x] Agent upgrade_artifacts_v11: no-recompile migration, cache result reuse, stats/merge/audit CLI + tests.
- [x] Root: integrate new projection into existing canonical source path; new-quality gates/protocol/conflicts; migration re-extraction helper.
- [x] Root: ELF/cjson O0-O3 regression, actual example/token comparison, docs/CLI verification and final review.

## Review focus
- False constant values from relocations, mutable/unknown object extents, PC base and partial accesses.
- Internal targets/aliases and prefixes/order/bytes unchanged between views.
- Reuse old source/PatchIR only with original artifact and symbol provenance verified.
- Visibility based on actual model ASM including data, never layout address drift.
- Exactly16 fields, all split/ASM->PatchIR/C conflicts checked globally.
