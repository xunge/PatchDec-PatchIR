# PatchDec V3.1 — compile-time context capture and offline normalization

This is an add-on to the existing PatchDec Dataset Builder (the documented `python -m patchdec` CLI and `configs/projects.yaml` schema). It does not replace the builder or migrate its database. The original builder sources were not available to test integration. The included selftest tests the documented frontend command/metadata protocol with a synthetic fixture, not actual project history.

## Install and test

Extract the ZIP into the project root (it contains `scripts/patchdec_v31/`). In the existing Python environment, `PyYAML` is required for setup. `clang-14`, `llvm-14` and other existing build dependencies remain required. `clang-format-14` is optional for normalization.

```bash
python scripts/patchdec_v31/selftest_v31.py --clang clang-14
```

## Prepare a new build root (one time)

Run from the project root. Do not reuse the old build database or compiled caches, because completed samples would skip the new compiler capture hook. The old Git repositories are linked, not cloned; avoid concurrent builders using these same repositories. Ensure the historical repository refs/configuration are pinned if exact sample reproduction is required. Fresh mining with changed refs can select a different population.

```bash
python scripts/patchdec_v31/patchdec_context_v31.py setup \
  --config configs/projects.yaml \
  --root workspace_v31 \
  --git-root workspace/git-histories \
  --out-config configs/projects_v31.yaml \
  --real-clang clang-14
```

Setup creates a new root, generated compiler wrapper, and new YAML configuration, forces `build.keep_units: true`, and increases the compile timeout to at least 600s. It fails if the new root/config/store already exists. The real original configuration and old root are untouched. An optional `--store /path/to/new/store` places the context cache on a separate disk. Keep the absolute location of the wrapper and scripts stable throughout a build. Use `--capture-timeout` and `--max-mb` to tune individual capture passes and size caps. Use your existing venv. `--config` and `--root` are global builder options and must precede the subcommand.

## Pilot

```bash
python -m patchdec --config configs/projects_v31.yaml --root workspace_v31 \
  mine --projects cjson,lz4,curl,libgit2 --limit-commits 100
python -m patchdec --config configs/projects_v31.yaml --root workspace_v31 \
  build --projects cjson,lz4,curl,libgit2 --opts 0,1,2,3 --jobs 4 \
  --limit-pairs 200 --allow-build-scripts
python -m patchdec --config configs/projects_v31.yaml --root workspace_v31 \
  export --projects cjson,lz4,curl,libgit2 --opts 0,1,2,3 \
  --out data/dataset_patch31_pilot
python scripts/patchdec_v31/patchdec_context_v31.py audit \
  --inputs data/dataset_patch31_pilot \
  --store workspace_v31/cache/contexts_v31 --deep
```

The audit MUST show nonzero rows and `rows_ok == rows`, with no `rows_failed`, before proceeding. The builder's exported `metadata.before_compile/after_compile.frontend` and `cwd` must match captured commands, and `metadata.module_ir_before/after` must point at byte-identical copies of the original full LLVM IR. Audit detects capture bypass and stale/modified artifacts. `--deep` also decompresses and verifies every referenced blob once per command. If capture fails, inspect the existing builder failures command; wrapper failures report `PATCHDEC_CONTEXT_CAPTURE_FAILED` and exit 86. Do not treat an empty or partially captured export as successful. The pilot only covers the newly mined candidate subset; use the full commands below after validating.

## Full build and export

The following project list is the 16 projects in the previous V2/V3 report. Use the same source refs and mining settings as before to reconstruct the earlier population; no guarantee of identical patch IDs if the mining population/configuration differs. Existing candidates and results in the old root are not migrated by this add-on.

```bash
PROJECTS=zlib,lz4,cjson,curl,libgit2,libwebp,mbedtls,pcre2,libxml2,libpng,libjpeg-turbo,libarchive,libevent,expat,jansson,json-c
python -m patchdec --config configs/projects_v31.yaml --root workspace_v31 \
  mine --projects "$PROJECTS"
python -m patchdec --config configs/projects_v31.yaml --root workspace_v31 \
  build --projects "$PROJECTS" --opts 0,1,2,3 --jobs 8 --allow-build-scripts
python -m patchdec --config configs/projects_v31.yaml --root workspace_v31 \
  export --projects "$PROJECTS" --opts 0,1,2,3 --target 100000 \
  --max-per-project 100000 --out data/dataset_patch31
python scripts/patchdec_v31/patchdec_context_v31.py audit \
  --inputs data/dataset_patch31 --store workspace_v31/cache/contexts_v31 \
  --report data/patch31_context_audit.json
```

Use `--retry-failed` on the existing builder when fixing capture/build errors. Already captured successful units may be reused within the new root. Existing partial outputs are not overwritten by the normalization export. Keep disk space under observation; preprocessing adds two compiler passes, and compressed context storage may be large. Header bytes and all preprocessed blobs use SHA-256 content-addressed gzip storage. Absolute-path-dependent marked source may differ across units even when plain preprocessed text is identical. No size or speed estimate is claimed for real projects. Use non-root, isolated build environments without secrets/network access for historical build scripts.

## Offline normalization (no historical worktree, Git or configuration replay)

```bash
python scripts/patchdec_v31/filter_normalize_patchdec_v3_1.py stats \
  --inputs data/dataset_patch31 \
  --context-store workspace_v31/cache/contexts_v31 \
  --cache data/normalization/v31.sqlite \
  --clang clang-14 --clang-format clang-format-14 --jobs 16 --allow-stdlib
python scripts/patchdec_v31/filter_normalize_patchdec_v3_1.py export \
  --cache data/normalization/v31.sqlite --require-units \
  --out data/dataset_patch31_normalized
```

For the pilot substitute `data/dataset_patch31_pilot`, `v31_pilot.sqlite`, and `data/dataset_patch31_pilot_normalized`. V3.1 does not need the old V2 cache, and validates the captured compiler version, command identity, full IR SHA-256, raw source snippet and decompressed context. It applies V3 contextual normalization and inverse-binding AST checks. The resulting target remains a contextual C fragment, not a standalone compilable C file. The original six-tuples are preserved. Normalized dependencies remain accessible by `normalization_context_used.before/after.command_id` in the store. No automatic full dependency declaration synthesis, semantic-equivalence proof, or full cross-optimization function consistency guarantee is provided. V3 alias mapping still uses names for external types/members, and may not distinguish same-spelling members in different record types. Some GNU extensions, unsupported flags, ambiguous source and changed macro-only logic can still fail. No original Git history is required at normalization time; the compressed context store and retained IR/object files must be available at their recorded paths. The stats cache is per invocation and does not resume interrupted scans.

## Inspect one historical translation unit

```bash
python scripts/patchdec_v31/patchdec_context_v31.py extract \
  --inputs data/dataset_patch31 --store workspace_v31/cache/contexts_v31 \
  --sample-id ACTUAL_SAMPLE_ID --side before --out data/context_example
```

The extracted directory contains `original.c`, `unit.i`, `unit.plain.i`, `unit.macros.i`, `macros.txt`, `context.json`, `dependencies.json`, and deduplicated raw dependency blobs. The manifest maps original paths to extracted blob filenames; it does not recreate arbitrary absolute paths. `macros.txt` is a convenience index of macro directive lines, not a complete replayable macro environment; the full trace is preserved in `unit.macros.i`.

## Capture and fidelity limitations

Only the documented single-C-file `clang -S -emit-llvm ... -o *.ll` command is captured. Other commands (version probes, CMake/Make configure commands and linker calls) pass through to real Clang. The wrapper uses the original compiler argv and cwd for the actual IR generation, and does two preprocessing passes while the historical files exist. The passes are separate from actual compilation; captured dependencies are checked before and after compilation but this does not prove exact equivalence. Volatile predefined macro tokens (`__DATE__`, `__TIME__`, `__TIMESTAMP__`) are recorded and conservatively rejected by offline normalization unless `--allow-volatile-macros` is explicitly used; detection can include unused macros and comments. The normalizer replays only recognized semantic flags, and fails closed for others. `#include` dependencies reported by Clang `-MD` are captured (including system headers); arbitrary non-header files consumed via other compiler extensions are not guaranteed captured. No untrusted generated C is executed by the capture/normalizer, but the original project build scripts are executable code. This add-on was tested with Clang 17, not the actual Clang 14 builder or all historical projects. Start with the pilot and use audit to establish coverage.
