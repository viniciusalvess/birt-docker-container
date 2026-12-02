#!/usr/bin/env bash
set -euo pipefail
version=${1:?usage: apply-customizations.sh VERSION}
"$(dirname "$0")/prepare-version.sh" "$version" --variant custom
echo "Required generated custom hooks use the shared Dockerfile and entrypoint."
