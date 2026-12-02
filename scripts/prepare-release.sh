#!/usr/bin/env bash
set -euo pipefail
version=${1:?usage: prepare-release.sh VERSION [--build] [--test]}
shift; build=0; test=0
while (($#)); do case "$1" in --build) build=1;; --test) test=1;; *) echo "Unknown option $1" >&2; exit 2;; esac; shift; done
"$(dirname "$0")/download-runtime.sh" "$version"
"$(dirname "$0")/prepare-version.sh" "$version" --variant all
"$(dirname "$0")/apply-customizations.sh" "$version"
if ((build)); then "$(dirname "$0")/build-image.sh" "$version" --all; fi
if ((test)); then for v in standard custom; do for p in production development; do "$(dirname "$0")/test-image.sh" "$version" --variant "$v" --profile "$p"; done; done; "$(dirname "$0")/full-validation.sh" "$version"; fi
echo "Release preparation completed for $version; inspect docs/implementation-progress.md before publishing."
