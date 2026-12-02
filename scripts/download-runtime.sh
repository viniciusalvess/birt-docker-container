#!/usr/bin/env bash
set -euo pipefail
version=${1:?usage: download-runtime.sh VERSION}
script_dir=$(cd "$(dirname "$0")" && pwd)
source "$script_dir/lib/python.sh"
"$PYTHON_BIN" "$script_dir/download-runtime.py" "$version"
