#!/usr/bin/env bash
set -euo pipefail
version=${1:?usage: test-image.sh VERSION --variant standard|custom --profile production|development}
shift; variant=custom; profile=production
while (($#)); do case "$1" in --variant) variant=${2:?}; shift;; --profile) profile=${2:?}; shift;; esac; shift; done
tag="$version"; [[ $variant == standard ]] && tag+="-standard"; [[ $profile == development ]] && tag+="-dev"
name="birt-test-${version}-${variant}-${profile}-$$"; context=${BIRT_CONTEXT_PATH:-birt-reports}; port=${BIRT_TEST_PORT:-}
case "$context" in ROOT|/) prefix='';; /*) prefix="$context";; *) prefix="/$context";; esac
cleanup(){ docker rm -f "$name" >/dev/null 2>&1 || true; }; trap cleanup EXIT
docker image inspect "viniciusalvess/birt-docker:$tag" >/dev/null
if [[ -n $port ]]; then publish="127.0.0.1:$port:8080"; else publish='127.0.0.1::8080'; fi
docker run -d --name "$name" -p "$publish" -e BIRT_CONTEXT_PATH="$context" "viniciusalvess/birt-docker:$tag" >/dev/null
if [[ -z $port ]]; then port=$(docker port "$name" 8080/tcp | awk -F: '{print $NF}'); fi
for i in {1..60}; do
  if curl -fsS "http://127.0.0.1:$port$prefix/healthz.jsp" >/dev/null && curl -fsS "http://127.0.0.1:$port$prefix/" >/dev/null; then echo "PASS $tag context=$context home"; exit 0; fi
  sleep 2
done
docker logs "$name"
echo "FAIL startup/context smoke test" >&2
exit 1
