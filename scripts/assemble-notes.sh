#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
"${PYTHON:-python3}" "$HERE/task.py" prepare "${1:?WORK}" "${2:?STAGE}"
