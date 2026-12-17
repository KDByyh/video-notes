#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
source "$HERE/runtime.sh"
exec "$PY" "$HERE/refetch.py" "$@"
