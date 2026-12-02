#!/usr/bin/env bash
# Resolve a usable Python 3 interpreter on Linux, WSL, and Git Bash on Windows.
resolve_python(){
  if [[ -n "${PYTHON:-}" ]]; then
    "$PYTHON" -c 'import sys; assert sys.version_info >= (3,10)' >/dev/null 2>&1 || { echo "PYTHON does not point to Python 3.10+: $PYTHON" >&2; return 2; }
    PYTHON_BIN=$PYTHON
  else
    local candidate
    for candidate in python3 python; do
      if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c 'import sys; assert sys.version_info >= (3,10)' >/dev/null 2>&1; then
        PYTHON_BIN=$candidate
        break
      fi
    done
    [[ -n "${PYTHON_BIN:-}" ]] || { echo 'Python 3.10+ is required (set PYTHON to its executable).' >&2; return 2; }
  fi
  export PYTHON_BIN
}
resolve_python
