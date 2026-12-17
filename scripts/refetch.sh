#!/usr/bin/env bash
# refetch.sh WORK STAGE NOTE.md [--min-width N] [--dry-run]
HERE="$(cd "$(dirname "$0")" && pwd)"
source "$HERE/runtime.sh"
set -euo pipefail

# Windows 上 "$PY" 往管道里写中文会按 GBK 编码，bash 拿到的就是乱码文件名
export PYTHONIOENCODING=utf-8

WORK="${1:?用法: refetch.sh WORK STAGE NOTE.md [--min-width N] [--dry-run]}"
DEST="${2:?缺少 STAGE}"
NOTE="${3:?缺少 NOTE.md}"
shift 3 || true

MINW=1280
DRY=0
while [ $# -gt 0 ]; do
  case "$1" in
    --min-width) MINW="$2"; shift 2 ;;
    --dry-run) DRY=1; shift ;;
    *) echo "未知参数：$1" >&2; exit 2 ;;
  esac
done

"$PY" "$HERE/task.py" check "$WORK" "$DEST"
SRC_JSON="$WORK/source.json"
[ -f "$SRC_JSON" ] || { echo "[refetch] 没有 $SRC_JSON，无法回取（源视频已删且没留来源）" >&2; exit 3; }

URL=$("$PY" -c "import json,sys;print(json.load(open(sys.argv[1],encoding='utf-8')).get('url',''))" "$SRC_JSON")
[ -n "$URL" ] || { echo "[refetch] source.json 里没有 url" >&2; exit 3; }
echo "[refetch] 来源：$URL"

# 缺哪些图：笔记里引用、磁盘上没有
MISSING=$("$PY" - "$NOTE" "$DEST" <<'PY'
import re, sys
from pathlib import Path
note, dest = Path(sys.argv[1]), Path(sys.argv[2])
text = note.read_text(encoding="utf-8", errors="replace")
if note.absolute().parent != dest.absolute() or note.is_symlink():
    sys.exit("正文必须在 STAGE")
for rel in dict.fromkeys(re.findall(r"!\[[^\]]*\]\((images/[^)]+)\)", text)):
    if not re.fullmatch(r"images/[^/\\]+[.]jpg", rel):
        sys.exit("非法图片路径")
    if not (dest / rel).is_file():
        print(rel)
PY
)
if [ -z "$MISSING" ]; then
  echo "[refetch] 没有缺失图片，无需回取"
  exit 0
fi

if [ "$DRY" != 1 ]; then
  for bin in yt-dlp ffmpeg ffprobe; do
    command -v "$bin" >/dev/null || { echo "缺少 $bin" >&2; exit 2; }
  done
  CACHE=$(mktemp -d "$WORK/refetch.XXXXXXXX")
  VIDEO=$(yt-dlp --ignore-config --no-overwrites --no-playlist --print after_move:filepath -f "bv*[height<=720]/b" -o "$CACHE/video.%(ext)s" -- "$URL")
  "$PY" "$HERE/task.py" record "$WORK" "$VIDEO" download 0
  trap '"$PY" "$HERE/task.py" cleanup "$WORK"' EXIT
  trap 'exit 130' INT TERM HUP
fi

echo "$MISSING" | while read -r rel; do
  [ -n "$rel" ] || continue
  base=$(basename "$rel")
  # 新命名：NN-HH-MM-SS-slug.jpg；旧命名没有时间戳，跳过并提示
  if ! printf '%s' "$base" | grep -qE '^[0-9]{2}-[0-9]{2}-[0-9]{2}-[0-9]{2}-'; then
    echo "[refetch] 跳过 $rel：文件名无时间戳（旧命名），请手动指定时间点" >&2
    continue
  fi
  ts=$(printf '%s' "$base" | cut -d- -f2-4)          # HH-MM-SS
  h=${ts%%-*}; rest=${ts#*-}; m=${rest%%-*}; s=${rest##*-}
  sec=$(( 10#$h * 3600 + 10#$m * 60 + 10#$s ))
  dst="$DEST/$rel"
  mkdir -p "$(dirname "$dst")"
  if [ "$DRY" = "1" ]; then
    echo "[refetch] (dry-run) $rel ← ${sec}s"
    continue
  fi
  ffmpeg -nostdin -hide_banner -loglevel error -n -ss "$sec" -i "$VIDEO" \
    -frames:v 1 -vf "scale=1920:-2" -q:v 2 "$dst"
  if [ -f "$dst" ]; then
    w=$(ffprobe -v error -select_streams v:0 -show_entries stream=width -of csv=p=0 "$dst")
    echo "[refetch] 补图 $rel ← ${sec}s (${w}px，要求 ≥${MINW})"
    [ "${w:-0}" -ge "$MINW" ] || echo "[refetch] ⚠ 宽度不足：$rel" >&2
  else
    echo "[refetch] 补图失败：$rel（时间点超出视频长度？）" >&2
  fi
done

echo "[refetch] 完成"
