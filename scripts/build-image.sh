#!/usr/bin/env bash
set -euo pipefail
version=${1:?usage: build-image.sh VERSION --variant standard|custom --profile production|development | --all}
shift
all=0; variant=; profile=
while (($#)); do case "$1" in --all) all=1;; --variant) variant=${2:?}; shift;; --profile) profile=${2:?}; shift;; *) echo "Unknown option: $1" >&2; exit 2;; esac; shift; done
root=$(cd "$(dirname "$0")/.." && pwd)
source "$root/scripts/lib/python.sh"
[[ -d "$root/$version/build/extracted/WebViewerExample" ]] || { echo "Prepared runtime missing for $version; run prepare-version first" >&2; exit 3; }
custom_hash=$("$PYTHON_BIN" "$root/scripts/hash-custom-inputs.py" "$version")
build_one(){ local v=$1 p=$2 tag; if [[ $v == custom ]]; then tag="${version}"; else tag="${version}-standard"; fi; [[ $p == development ]] && tag+="-dev"; docker build -f "$root/$version/Dockerfile" --build-arg BIRT_VERSION="$version" --build-arg BIRT_VARIANT="$v" --build-arg BIRT_PROFILE="$p" --build-arg CUSTOM_INPUT_HASH="$custom_hash" -t "viniciusalvess/birt-docker:$tag" "$root"; }
if ((all)); then for v in standard custom; do for p in production development; do build_one "$v" "$p"; done; done; else [[ $variant =~ ^(standard|custom)$ && $profile =~ ^(production|development)$ ]] || { echo "Specify valid --variant and --profile, or --all" >&2; exit 2; }; build_one "$variant" "$profile"; fi
