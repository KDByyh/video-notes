#!/usr/bin/env bash
# Install a fresh Linux skill without touching existing skills or environments.
set -euo pipefail
usage() {
  echo 'Usage: bash setup.sh codex|dsh'
}
case "${1:-}" in
  codex) root="${CODEX_HOME:-$HOME/.codex}" ;;
  dsh) root="${DSH_HOME:-$HOME/.dsh}" ;;
  -h|--help) usage; exit 0 ;;
  *) usage >&2; exit 2 ;;
esac
[[ $# == 1 ]] || { usage >&2; exit 2; }
if [[ $OSTYPE != linux* ]] || (( BASH_VERSINFO[0] * 100 + BASH_VERSINFO[1] < 403 )); then
  echo '需要 Linux 和 Bash 4.3+' >&2
  exit 2
fi
target="$root/skills/video-notes"
if [[ -e "$target" || -L "$target" ]]; then
  echo "目标已存在，未覆盖。升级请参阅 INSTALL.md：$target" >&2
  exit 1
fi
for tool in ffmpeg ffprobe; do
  "$tool" -version >/dev/null || { echo "需要 $tool" >&2; exit 2; }
done
repo=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$repo/scripts/runtime.sh"
data="${XDG_DATA_HOME:-$HOME/.local/share}/video-notes"
mkdir -p "$data"
envdir=$(mktemp -d "$data/env-XXXXXXXX")
echo "独立环境：$envdir"
"$PY" -m venv "$envdir"
export PYTHON="$envdir/bin/python"
"$PYTHON" -m pip install -r "$repo/requirements-core.txt"
"$PYTHON" -c 'import PIL.Image, yaml'
bash "$repo/scripts/selftest.sh"
archive="$envdir/video-notes.zip"
digest=$("$PYTHON" "$repo/package.py" build "$archive")
mkdir -p "$root/skills"
"$PYTHON" "$repo/package.py" install "$archive" "$digest" "$target"
printf 'SKILL=%q\nPYTHON=%q\n' "$target" "$PYTHON"
printf '请用 %s/SKILL.md 和解释器 %s，现在总结我指定的视频。\n' "$target" "$PYTHON"
