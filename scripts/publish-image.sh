#!/usr/bin/env bash
set -euo pipefail

version=${1:?usage: publish-image.sh VERSION --all [--dry-run] [--authorize] [--replace-existing]}
shift
all=0
dry=0
authorize=0
replace_existing=0
while (($#)); do
  case "$1" in
    --all) all=1 ;;
    --dry-run) dry=1 ;;
    --authorize) authorize=1 ;;
    --replace-existing) replace_existing=1 ;;
    *) echo "Unknown option: $1" >&2; exit 2 ;;
  esac
  shift
done
((all)) || { echo 'Pass --all to select the four explicit release tags.' >&2; exit 2; }

tags=("$version" "$version-dev" "$version-standard" "$version-standard-dev")
variants=(custom custom standard standard)
profiles=(production development production development)
images=()

is_registry_or_auth_failure() {
  local message=${1,,}
  local pattern='unauthorized|authentication[[:space:]]required|no[[:space:]]basic[[:space:]]auth[[:space:]]credentials|denied|forbidden|toomanyrequests|too[[:space:]]many[[:space:]]requests|rate.?limit|(^|[^0-9])429([^0-9]|$)|connection[[:space:]]refused|connection[[:space:]]reset|failed[[:space:]]to[[:space:]]resolve|no[[:space:]]such[[:space:]]host|name[[:space:]]or[[:space:]]service[[:space:]]not[[:space:]]known|network[[:space:]]is[[:space:]]unreachable|no[[:space:]]route[[:space:]]to[[:space:]]host|i/o[[:space:]]timeout|context[[:space:]]deadline[[:space:]]exceeded|tls[[:space:]]handshake|proxyconnect|unexpected[[:space:]]eof|(^|[^0-9])(500|502|503|504)([^0-9]|$)|error[[:space:]]during[[:space:]]connect'
  [[ $message =~ $pattern ]]
}

is_definitive_missing_manifest() {
  local message=$1
  local pattern='(^|[[:space:]:])no[[:space:]]such[[:space:]]manifest([:[:space:]]|$)|(^|[[:space:]:])manifest[[:space:]]unknown([:[:space:]]|$)'
  is_registry_or_auth_failure "$message" && return 1
  [[ $message =~ $pattern ]]
}

label_format='{{index .Config.Labels "org.opencontainers.image.version"}}|{{index .Config.Labels "io.viniciusalvess.birt.variant"}}|{{index .Config.Labels "io.viniciusalvess.birt.profile"}}'

# Verify all local images and their labels before consulting the registry or
# pushing anything. This prevents an incomplete local set causing partial release.
for i in "${!tags[@]}"; do
  image="viniciusalvess/birt-docker:${tags[$i]}"
  if metadata=$(docker image inspect --format "$label_format" "$image" 2>&1); then
    :
  else
    code=$?
    echo "Required local image is missing or could not be inspected: $image (docker exit $code): $metadata" >&2
    exit 3
  fi
  IFS='|' read -r actual_version actual_variant actual_profile <<<"$metadata"
  if [[ $actual_version != "$version" || $actual_variant != "${variants[$i]}" || $actual_profile != "${profiles[$i]}" ]]; then
    echo "Image metadata mismatch for $image. Expected version=$version variant=${variants[$i]} profile=${profiles[$i]}; received '$metadata'." >&2
    exit 3
  fi
  images+=("$image")
  echo "Validated local image $image ($actual_variant/$actual_profile)"
done

for image in "${images[@]}"; do echo "docker push $image"; done

if ((dry)); then
  echo 'DRY RUN: no registry checks or images pushed'
  exit 0
fi
((authorize)) || { echo 'Publishing requires explicit --authorize.' >&2; exit 4; }

# Check all remote tags first. Treat only a definitive missing-manifest response
# as absence. Authentication, rate-limit, connectivity and unknown errors fail closed.
for image in "${images[@]}"; do
  if output=$(docker manifest inspect "$image" 2>&1); then
    if ((replace_existing)); then
      echo "Remote tag exists and replacement was explicitly authorized: $image"
      continue
    fi
    echo "Remote tag already exists; refusing overwrite: $image. Use --replace-existing together with --authorize to explicitly replace existing tags." >&2
    exit 5
  else
    code=$?
  fi
  if ! is_definitive_missing_manifest "$output"; then
    echo "Could not confirm that remote tag is absent; refusing to publish $image (docker exit $code): $output" >&2
    exit 6
  fi
  echo "Remote tag is absent and may be published: $image"
done

for image in "${images[@]}"; do
  if output=$(docker push "$image" 2>&1); then
    [[ -z $output ]] || printf '%s\n' "$output"
    echo "Published $image"
  else
    code=$?
    echo "Docker push failed for $image (exit $code): $output" >&2
    exit "$code"
  fi
done

echo 'Publishing completed. The latest tag was not changed.'
