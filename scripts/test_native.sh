#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$ROOT"
# Original tests call unsuffixed binaries. Scope the aliases to this shell.
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
for t in opt clang lli; do
  path=$(command -v "$t-18")
  ln -s "$path" "$tmp/$t"
done
export PATH="$tmp:$PATH"
export PATCHIR_PLUGIN="${PATCHIR_PLUGIN:-$ROOT/build/PatchIR.so}"
[[ -f "$PATCHIR_PLUGIN" ]]
python -m unittest discover -s tests -v
python -m unittest discover -s integration_tests -v
