# Minimal source diff and task quality implementation plan

**Goal:** Fix P0 source diff inflation on actual33 rows without changing source/ASM; targeted SSA improvement, task-only dedup, endpoint group protection, visibility diagnostics.
**Execution:** Continue approved implementation workflow with TDD, independent owned tasks and final review. No new design approval required for explicit corrective requirements.
**Input:** /home/jiang/projects/patchdec/dataset_cjson_examples_20261208_072647/train.jsonl (33 rows,235 existing C changed lines,137 ordinary line candidate).
**Constraints:** Clang18/LLVM18, existing CFG/block matching unchanged,16 fields, no source normalization change, no full historical compile. Preserve independent optimization rows in minimal data. Existing artifacts immutable.

- [x] Source task: RED real inflated/AST tie/roundtrip tests; choose validated least changed-line candidate, AST wins ties; recurse changed AST child ranges with line candidates rather than wholesale replacements. Version and candidate diagnostics. Own source_diff.py and structural tests.
- [x] Task/split task: RED duplicate/conflict/all-opt-retention and endpoint component tests; add standalone minimal->SFT converter with optional per-task dedup, quarantine all conflicting labels/cross-split input; add raw endpoint+patch connected groups to global index, preserving split policies conservatively. Own new task_data.py/CLI, store.py, relevant tests. No minimal schema additions.
- [x] Root SSA: freeze decode O3 old analysis, RED role-based recursive PHI/branch/dataflow test, add conservative one-to-one SSA-only evidence. Preserve CFG region matching unchanged and parse_object53 regression.
- [x] Root refresh/report: add scoped refresh allowing saved verified PIR reuse when only source Diff changed; force targeted affected functions when requested. Verify original artifacts/symbol identity/plugin/PIR roundtrip; no stale source label metrics, re-run all task conflicts. Internal visibility counts with honest unobservable/unknown attribution, no information injected.
- [x] Root real33 regression: per-sample old/new C/PIR lines, both reconstructions, source/ASM equality, task unique counts, endpoint components, quality stats. Reuse cached results for unaffected rows; verify originals with native tools; README runnable commands and final full tests.
- [x] Independent read-only review, resolve concrete findings, final evidence report.

Ruling: ordinary line candidate is authoritative bound; AST is only a tie breaker. No generic claim of global semantic equivalence or exact optimized-away-source attribution. Conflicting input groups are quarantined wholly, never pick arbitrary labels.

Completed: actual33 235→137 C lines; PIR661→645 (O3 decoder29→21); 29 reused/5 regeneratedIR, no Ccompile.257tests+77subtests pass;33 native audit issue-free. No minimal row dedup.
