#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
source "$HERE/runtime.sh"
"$PY" "$HERE/publish.py" "${1:?WORK}" "${2:?STAGE}" "${@:3}"
