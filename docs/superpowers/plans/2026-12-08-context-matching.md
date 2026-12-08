# Context matching implementation plan

> Execute with superpowers:subagent-driven-development / executing-plans. User approved the design and implementation; continue without another approval gate.

**Goal:** Reliable context-sensitive block/SSA identities, structural C diff, and no-compile artifact refresh.
**Architecture:** Extend existing evidence, retain actual instructions and source. Shared context assessment gates block candidates; partial PHIs independent. Source-only AST anchors feed existing full-context line protocol. Refresh validates historical artifacts and forces new PatchIR.
**Tech Stack:** Python, existing LLVM18 native analysis, optional tree-sitter C / reliable AST source parser, SQLite.
**Spec:** ../specs/2026-12-08-context-matching-design.md (approved).

## Global constraints
Clang18, current Intel assembly,16 fields,真实优化/内联差异不变。无全量历史编译。无Git元数据，原目录增量修改，不提交。已有历史产物保持只读。

## Review focus
- Repeated instruction shapes before/after distinct calls must not force correspondence.
- Partial same-type PHIs retain independently; unknown inputs never positive evidence.
- Loop split / block split may preserve computations, not force block1:N identity.
- Structural diff never changes source and must roundtrip both directions; parse failure falls back.
- Refresh forbids old PatchIR result reuse, freezes mode/code/plugin/artifact identity.

## Tasks
- [x] Root CFG/SSA: add failing context/PHI fixtures and real parse_object check; run RED; add graph/call/loop/dominance assessment and region confidence; integrate every block matcher, SSA contexts, iterative PHIs; GREEN and existing alignment tests.
  Files: patchir/align.py, new patchir/control_context.py, patchir/alignment_quality.py, tests/test_context_alignment.py.
- [x] AST task: failing duplicate braces/nested blocks/fallback tests; source-only source_diff(before,after,mode='ast')->str and source_diff_details()->(str,dict); integrate normalizer and source-diff script, never generic IR full_diff; modes ast/line; GREEN.
  Files owned by agent: patchdec_pipeline/source_diff.py, scripts/generate_source_diffs.py, scripts/patchdec_v323/filter_normalize_patchdec_v3_2_3.py, tests/test_structural_source_diff.py. Root handles scheduler mode forwarding if needed.
- [x] Refresh task: failing tests for forced augment/preserved assembly/16fields/resume; new refresh subcommand on upgrade CLI, validate immutable prior artifacts, only source diff+PatchIR regenerated, new label conflict/splits, progress/report; GREEN.
  Files owned by agent: patchdec_pipeline/upgrade.py, patchdec_pipeline/refresh.py, integration_tests/test_refresh.py. Consumes source_diff_details(before,after,mode)->(str,dict), root provides context matching.
- [x] Root regression: capture old analysis/results from unchanged cached modules; re-run all requested cached functions, generate per-sample report including changed lines/identity/known structural assertions/verifier/roundtrip. No historical compile.
- [x] Independent review; fix evidenced issues; full pytest and real native audits. Update README, version fingerprints/modes, commands, real before-after report and this ledger.

Ruling: use agent-independent code ownership for C diff and refresh; root owns matching. Existing no-Git workspace edited in place as prior approved work. No repeated design confirmation because user explicitly approved execution.

Completion: 239 tests +77 subtests passed.12 cached real regressions passed; final refresh63 variants,0 failures,62 published (one empty PatchIR quality gate). No historical C compile. Independent reviews confirmed fixes.
