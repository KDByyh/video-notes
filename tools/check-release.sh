#!/usr/bin/env bash
# Run from a local checkout or a clean CI workspace. Never deploy to a host.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
source scripts/runtime.sh
export PYTHON="$PY"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
export VIDEO_NOTES_QUEUE_DIR="$tmp/queue"
unset VIDEO_NOTES_TASK_ID PYTHONPATH
for file in setup.sh scripts/*.sh tools/*.sh; do bash -n "$file"; done
"$PY" -m py_compile package.py release.py scripts/*.py webhook/*.py tests/*.py
"$PY" -m unittest discover -s tests
bash scripts/selftest.sh
"$PY" release.py build "$tmp/release.zip"
"$PY" release.py audit "$tmp/release.zip" > "$tmp/audit.json"
"$PY" -m zipfile -e "$tmp/release.zip" "$tmp/bundle"
(
  cd "$tmp/bundle"
  sha256sum -c SHA256SUMS
  "$PY" package.py install video-notes.zip "$(awk '$2=="video-notes.zip"{print $1}' SHA256SUMS)" "$tmp/独立 安装"
)
mkdir "$tmp/work"
cd "$tmp/work"
"$PY" "$tmp/bundle/package.py" verify "$tmp/独立 安装"
"$PY" "$tmp/独立 安装/scripts/library.py" obsidian --help | grep -- '--cards-check'
bash "$tmp/独立 安装/scripts/selftest.sh"
