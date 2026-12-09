#!/usr/bin/env bash
# All configured local histories, O0/O1/O2/O3; no PatchIR plugin required.
set -euo pipefail
HERE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
PD=${PATCHDEC_ROOT:-$(dirname "$HERE")/patchdec-dataset}
PY=${PYTHON:-$PD/.venv/bin/python}
exec "$PY" "$HERE/scripts/generate_llvm_dataset.py" \
  --patchdec-root "$PD" \
  --git-root "${GIT_ROOT:-$(dirname "$HERE")/git-histories}" \
  --base-config "${BASE_CONFIG:-$PD/configs/projects.yaml}" \
  --work-root "${WORK_ROOT:-$(dirname "$HERE")/runs/clang18_full_llvm_all45}" \
  --out "${DATASET_OUT:-$(dirname "$HERE")/dataset_clang18_full_llvm}" \
  --batch-size 5 --batch-processes 9 \
  --build-jobs 1 --inner-jobs 1 --normalize-jobs 1 \
  --global-build-jobs "${GLOBAL_BUILD_JOBS:-9}" \
  --global-normalize-jobs "${GLOBAL_NORMALIZE_JOBS:-9}" \
  --opts 0,1,2,3 --limit-commits 0 --limit-pairs 0 \
  --clang clang-18 --llc llc-18 --objdump llvm-objdump-18 \
  --clang-format clang-format-18 --libclang /usr/lib/llvm-18/lib/libclang.so.1 \
  --opt opt-18 --assembly-mode function-only \
  --assembly-format compact --assembly-data-mode referenced-constants --progress "$@"
