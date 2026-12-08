#!/usr/bin/env bash
# Local histories only. Each batch has its own state; no dataset generation at install time.
set -euo pipefail
HERE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
PD=${PATCHDEC_ROOT:-$(dirname "$HERE")/patchdec-dataset}
PY=${PYTHON:-$PD/.venv/bin/python}
exec "$PY" "$HERE/scripts/generate_dataset.py" \
  --patchdec-root "$PD" \
  --git-root "${GIT_ROOT:-$(dirname "$HERE")/git-histories}" \
  --base-config "${BASE_CONFIG:-$PD/configs/projects.yaml}" \
  --work-root "${WORK_ROOT:-$(dirname "$HERE")/runs/clang18_v11_all45}" \
  --out "${DATASET_OUT:-$(dirname "$HERE")/dataset_clang18_v11}" \
  --batch-size 5 --batch-processes 9 \
  --build-jobs 1 --inner-jobs 1 --normalize-jobs 1 --patchir-jobs 1 \
  --global-build-jobs "${GLOBAL_BUILD_JOBS:-9}" \
  --global-normalize-jobs "${GLOBAL_NORMALIZE_JOBS:-9}" \
  --global-patchir-jobs "${GLOBAL_PATCHIR_JOBS:-9}" \
  --opts 0,1,2,3 \
  --clang clang-18 --llc llc-18 --objdump llvm-objdump-18 \
  --clang-format clang-format-18 --libclang /usr/lib/llvm-18/lib/libclang.so.1 \
  --opt opt-18 --plugin "$HERE/build/PatchIR.so" \
  --view model --assembly-mode function-only \
  --assembly-format compact --assembly-data-mode referenced-constants \
  --export-profile training-minimal --cohort common --progress "$@"
