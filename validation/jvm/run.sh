#!/usr/bin/env bash
set -eu
here="$(cd -- "$(dirname -- "$0")" && pwd)"
if [ "$#" -lt 1 ] || [ "$#" -gt 2 ]; then
  echo "Usage: bash run.sh /path/to/checkout-or-archive.zip [output.json]" >&2
  exit 2
fi
py="${PYTHON:-python3}"
args=(--repo "$1" --check)
if [ "$#" -eq 2 ]; then
  args+=(--out "$2")
fi
"$py" -I -B "$here/selftest.py"
"$py" -I -B "$here/run.py" "${args[@]}"
