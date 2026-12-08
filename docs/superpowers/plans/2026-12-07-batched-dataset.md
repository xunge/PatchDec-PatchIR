# Batched dataset implementation plan

> Execute inline using executing-plans and test-driven-development.

**Goal:** Implement the approved batched Clang 18 pipeline and minimal training export.
**Architecture:** Isolated batch subprocesses, optional progress events, global SQLite reconciliation.
**Tech Stack:** Python stdlib, PyYAML, existing PatchDec and LLVM 18.
**Spec:** docs/superpowers/specs/2026-12-07-batched-dataset-design.md

## Global constraints
- Do not run real dataset generation. Preserve Git histories and existing workspaces.
- LLVM major 18 only; independent workspaces; fixed splits; 12 content + 4 identity fields.
- Current project is not a Git checkout: work in place, no commits/worktrees.

## Review focus
- Cross-batch duplicate/conflicting inputs must be blocked globally.
- Resume must reject changed refs/config/tools/code and damaged completed outputs.
- Missing tools/profiles and invalid batch counts must fail before creating workspaces.
- Stage/process failure and interruption must not publish partial datasets.
- Missing raw ASM and invalid Diff must never silently enter final output.

## Tasks
1. [x] Test minimal projection and cross-cache collision reconciliation RED, implement minimal.py and merge.py, GREEN.
2. [x] Test partition/config/resume/progress/process failure RED; implement generation.py and CLI wrapper, GREEN.
3. [x] Add optional progress hooks to original stages and enforce LLVM 18 defaults; verify controlled Git/compiler fixture.
4. [x] Document executable commands, run integration + native and upstream regression suites, review and fix.

## Execution ledger
- User explicitly authorized implementation of the preceding design; no additional approval requested.
- In-place edits are necessary because this directory has no Git metadata.

- Tasks 1–4 complete: RED→GREEN tests cover minimal projection, cross-batch conflict isolation,
  worker reuse, completed-cache recovery, CXX basename handling, detached-process cancellation,
  checkpoint damage refusal, global progress and safe restart of uncommitted empty indexes.
- Independent reviewer found three P1 issues (worker setsid reuse, post-normalize publication
  crash window, detached descendants); all addressed with regression coverage.
- Verification: native regression 149 tests, 14 skipped, no failures; final integration 20 passed
  including three disposable Git projects / two reused workers / real LLVM18; upstream 6 passed.
- Read-only preflight: 45 real local projects / nine groups of five; no production work or dataset
  directories created. Default preflight correctly reports missing system clang-format-18.
- Test-only formatter was unpacked under /tmp, with no system installation. Final docs instruct
  apt installation. Actual pipeline uses the existing upstream Python venv with its parser dependencies.
- Ruling: retain current canonical C normalization (not variables-only) and strict common cohort,
  matching the approved design. Internal build/capture artifacts remain outside final training output.
