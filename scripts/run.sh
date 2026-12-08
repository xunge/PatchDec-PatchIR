#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ $# -lt 2 || $# -gt 3 ]]; then
  echo "Usage: $0 before.ll after.ll [output-directory]" >&2
  exit 2
fi
cmake -S "$root" -B "$root/build" -DLLVM_DIR="$(llvm-config --cmakedir)" -DCMAKE_BUILD_TYPE=Release
cmake --build "$root/build" -j "${PATCHIR_JOBS:-2}"
# Prepend our project before the caller's current directory; preserve relative arguments.
python3 -c 'import sys; sys.path.insert(0, sys.argv.pop(1)); from patchir.__main__ import main; raise SystemExit(main())' \
  "$root" compare "$1" "$2" -o "${3:-patchir-output}"
