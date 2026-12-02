#!/usr/bin/env bash
set -euo pipefail
version=${1:?usage: full-validation.sh VERSION}
root=$(cd "$(dirname "$0")/.." && pwd)
source "$root/scripts/lib/python.sh"
export BIRT_VERSION="$version"
"$PYTHON_BIN" "$root/tests/full_validation.py"
