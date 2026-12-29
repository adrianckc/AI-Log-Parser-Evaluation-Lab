#!/usr/bin/env bash
set -eu
here="$(cd -- "$(dirname -- "$0")" && pwd)"
if [ "$#" -ne 1 ]; then
  echo "Usage: bash run.sh /path/to/checkout-or-archive.zip" >&2
  exit 2
fi
out="$here/result-$(date -u +%Y%m%dT%H%M%SZ)-$$.json"
py="${PYTHON:-python3}"
"$py" -I -B "$here/selftest.py"
"$py" -I -B "$here/run.py" --repo "$1" --out "$out"
"$py" -I -B "$here/check.py" "$out"
