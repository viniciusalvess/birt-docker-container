#!/usr/bin/env bash
set -euo pipefail
version=${1:?usage: prepare-version.sh VERSION --variant standard|custom|all}
shift; variant=all
script_dir=$(cd "$(dirname "$0")" && pwd)
source "$script_dir/lib/python.sh"
while (($#)); do case "$1" in --variant) variant=${2:?}; shift;; *) echo "Unknown option $1" >&2; exit 2;; esac; shift; done
case "$variant" in standard|custom|all) ;; *) echo 'variant must be standard, custom, or all' >&2; exit 2;; esac
"$(dirname "$0")/verify-runtime.sh" "$version"
if [[ $variant == custom || $variant == all ]]; then
 [[ -f "$(dirname "$0")/../custom/$version/customization.json" ]] || { echo "No customization manifest for $version" >&2; exit 4; }
 "$PYTHON_BIN" -m json.tool "$script_dir/../custom/$version/customization.json" >/dev/null
 "$PYTHON_BIN" "$script_dir/verify-custom-dependencies.py" "$script_dir/../custom/$version/jdbc" "$script_dir/../custom/$version/dependencies.json"
fi
echo "Prepared $variant inputs for $version."
