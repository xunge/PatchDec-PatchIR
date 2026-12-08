#!/usr/bin/env bash
# Run only explicit stages. Original PatchDec history builder remains external.
set -euo pipefail
HERE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
: "${PATCHDEC_ROOT:?Set PATCHDEC_ROOT to the original patchdec-dataset repository}"
: "${BATCH:?Set BATCH, e.g. 1}"
cd "$PATCHDEC_ROOT"
CONFIG=${CONFIG:-configs/projects_v31_fixed.yaml}
WORKSPACE=${WORKSPACE:-workspace_v31}
CONTEXT_STORE=${CONTEXT_STORE:-$WORKSPACE/cache/contexts_v31}
RAW=${RAW:-data/dataset_patch31_batch${BATCH}}
CACHE=${CACHE:-data/normalization/v323_batch${BATCH}.sqlite}
NORMALIZED=${NORMALIZED:-data/dataset_patch323_batch${BATCH}_normalized}
JOBS=${JOBS:-16}
CLANG=${CLANG:-clang-18}
OBJDUMP=${OBJDUMP:-llvm-objdump-18}
FORMAT=${FORMAT:-clang-format-18}
PYTHON=${PYTHON:-python3}
mkdir -p data/normalization
script="$HERE/scripts/patchdec_v323"
for stage in "$@"; do
  case "$stage" in
    clone|mine|build|export-raw)
      : "${PROJECTS:?Set PROJECTS to actual comma-separated configured project names}"
      case "$stage" in
        clone|mine) "$PYTHON" -m patchdec --config "$CONFIG" --root "$WORKSPACE" "$stage" --projects "$PROJECTS" ;;
        build) "$PYTHON" -m patchdec --config "$CONFIG" --root "$WORKSPACE" build --projects "$PROJECTS" --opts 0,1,2,3 --jobs "$JOBS" --allow-build-scripts ;;
        export-raw) "$PYTHON" -m patchdec --config "$CONFIG" --root "$WORKSPACE" export --projects "$PROJECTS" --opts 0,1,2,3 --out "$RAW" ;;
      esac ;;
    audit-raw) "$PYTHON" "$script/patchdec_context_v31.py" audit --inputs "$RAW" --store "$CONTEXT_STORE" --deep ;;
    stats|resume-stats)
      extra=(); [[ "$stage" != resume-stats ]] || extra+=(--resume)
      "$PYTHON" "$script/filter_normalize_patchdec_v3_2_3.py" stats --inputs "$RAW" --context-store "$CONTEXT_STORE" --cache "$CACHE" --clang "$CLANG" --clang-format "$FORMAT" --objdump "$OBJDUMP" --jobs "$JOBS" --allow-stdlib --verify-ir --symbol-mode variant-local --assembly-mode function-only "${extra[@]}" ;;
    export) "$PYTHON" "$script/filter_normalize_patchdec_v3_2_3.py" export --cache "$CACHE" --require-units --out "$NORMALIZED" ;;
    audit) "$PYTHON" "$script/audit_export_v323.py" --inputs "$NORMALIZED" --deep --objdump "$OBJDUMP" --report "data/v323_batch${BATCH}_audit.json" ;;
    *) echo "Unknown stage: $stage" >&2; exit 2 ;;
  esac
done
