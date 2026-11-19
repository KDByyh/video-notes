#!/usr/bin/env bash
# refetch.sh —— 按笔记里的图片名，把缺失/糊掉的图从原视频补回来
#
# 前提：WORK/source.json（fetch-hd.sh 写的），里面有 url 和原始分辨率。
# 只下载 ≤720P，且只在真缺图时触发；补完可以把 WORK/refetch.mp4 删掉。
#
# 用法:
#   bash refetch.sh WORK DEST_DIR NOTE.md [--min-width 1280] [--dry-run]
# 例:
#   bash refetch.sh .work/BV1xx ./视频总结/短名 "./视频总结/短名/xxx-视频总结.md"
set -euo pipefail

# Windows 上 python 往管道里写中文会按 GBK 编码，bash 拿到的就是乱码文件名
export PYTHONIOENCODING=utf-8

WORK="${1:?用法: refetch.sh WORK DEST_DIR NOTE.md [--min-width N] [--dry-run]}"
DEST="${2:?缺少 DEST_DIR}"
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

SRC_JSON="$WORK/source.json"
[ -f "$SRC_JSON" ] || { echo "[refetch] 没有 $SRC_JSON，无法回取（源视频已删且没留来源）" >&2; exit 3; }

URL=$(python -c "import json,sys;print(json.load(open(sys.argv[1],encoding='utf-8')).get('url',''))" "$SRC_JSON")
[ -n "$URL" ] || { echo "[refetch] source.json 里没有 url" >&2; exit 3; }
echo "[refetch] 来源：$URL"

# 缺哪些图：笔记里引用、磁盘上没有
MISSING=$(python - "$NOTE" "$DEST" <<'PY'
import re, sys
from pathlib import Path
note, dest = Path(sys.argv[1]), Path(sys.argv[2])
text = note.read_text(encoding="utf-8", errors="replace")
for rel in re.findall(r"!\[[^\]]*\]\((images/[^)\s]+)\)", text):
    if not (dest / rel).is_file():
        print(rel)
PY
)
if [ -z "$MISSING" ]; then
  echo "[refetch] 没有缺失图片，无需回取"
  exit 0
fi

VIDEO="$WORK/refetch.mp4"
if [ ! -f "$VIDEO" ] && [ -f "$WORK/video.mp4" ]; then
  VIDEO="$WORK/video.mp4"
fi
if [ ! -f "$VIDEO" ]; then
  if [ "$DRY" = "1" ]; then
    echo "[refetch] (dry-run) 将下载 ≤720P：$URL"
  else
    echo "[refetch] 下载 ≤720P（只补图，不重下 1080P）…"
    yt-dlp -f "bv*[height<=720]/b" --no-warnings --merge-output-format mp4 \
      -o "$WORK/refetch.%(ext)s" "$URL" 2>&1 | tail -2
  fi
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
  ffmpeg -hide_banner -loglevel error -y -ss "$sec" -i "$VIDEO" \
    -frames:v 1 -vf "scale=1920:-2" -q:v 2 "$dst"
  if [ -f "$dst" ]; then
    w=$(ffprobe -v error -select_streams v:0 -show_entries stream=width -of csv=p=0 "$dst")
    echo "[refetch] 补图 $rel ← ${sec}s (${w}px，要求 ≥${MINW})"
    [ "${w:-0}" -ge "$MINW" ] || echo "[refetch] ⚠ 宽度不足：$rel" >&2
  else
    echo "[refetch] 补图失败：$rel（时间点超出视频长度？）" >&2
  fi
done

echo "[refetch] 完成；如需清理可 rm -f $VIDEO"
