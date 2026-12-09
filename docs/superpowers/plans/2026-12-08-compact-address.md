# Compact address implementation plan

Goal: add an independent compact-address view; freeze Full, V1, V2 and all core algorithms.
Architecture: independent LLVM18 oracle and AddressContext subclass; reuse frozen V2 rule projector and read-only structural checks. Separate exporter and manifest bind actual module DataLayouts and source hashes. Never infer layout from strings.

- [x] Test and implement compact byte/scale/constant syntax, explicit typed fallback, safe array paths, negative/overflow cases.
- [x] Test and implement separate immutable exporter, audit, resume and CLI from Full or existing V2.
- [x] Run real33 four-profile/tokenizer/quality comparison; verify frozen hashes.
- [x] Update README, commands, per-sample report and run full tests plus fresh review.

Safety decisions: compact default is actual AS0 with pointer/index64 proven per module, not a universal LLVM assumption. Other layouts keep explicit full syntax. Omitted index types must exactly match proven index64. Inbounds collapse only one nonzero sequential/struct contribution with representable native stride/offset; multiple independently constrained contributions remain raw. Existing V2 is never rewritten on disk. No commits or history compilation.

Verification ledger: new address tests RED (missing module) → 11 passed; exporter tests RED (missing module) → real33 export/audit plus portable resume/fallback tests passed. Fresh reviewer found stale comparison audit; tamper test RED (false success) → GREEN after fresh audit. Final four-profile audit 33 paired, no issues, compact Diff94961 chars/54621 tokens. Frozen source/ASM/matching/Full/V1/V2 hashes verified. Full suite result recorded in report after completion.

Final evidence: full tests+integration suite 347 passed, 2 opt-in skips, 77 subtests passed (257.16s); separately added post-export tamper regression 1 passed after RED→GREEN. Fresh four-profile native-backed replay audit issues=[]; no new conflicts, no empty patches; git diff --check clean.
