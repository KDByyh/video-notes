#!/usr/bin/env bash
# assemble-notes.sh —— 生成产物目录（images + md 骨架）并清理大文件
# 用法: assemble-notes.sh WORK_DIR DEST_DIR "短名"
#   WORK_DIR  素材目录（含 frames/、sheets/）
#   DEST_DIR  产物目录（视频总结/<短名>/）
#   "短名"    仅用于提示
set -euo pipefail

WORK="${1:?用法: assemble-notes.sh WORK_DIR DEST_DIR 短名}"
DEST="${2:?缺少 DEST_DIR}"
NAME="${3:-video}"

mkdir -p "$DEST/images"

# 1) 把关键帧索引复制一份到产物目录，方便回溯（WORK 与 DEST 相同时跳过，避免同路径 cp 报错）
copy_index() {
  local src="$1" dst="$2"
  [ -f "$src" ] || return 0
  [ "$(cd "$(dirname "$src")" && pwd)/$(basename "$src")" = "$(cd "$(dirname "$dst")" && pwd)/$(basename "$dst")" ] && return 0
  cp "$src" "$dst"
}
copy_index "$WORK/frames_index.txt" "$DEST/frames_index.txt"
copy_index "$WORK/sheets_index.txt" "$DEST/sheets_index.txt"

# 2) 清理素材目录里的大文件
rm -f "$WORK"/video.mp4 "$WORK"/video.f*.mp4 "$WORK"/video.f*.m4a "$WORK"/*.m4a 2>/dev/null || true
rm -f "$WORK"/showinfo.log "$WORK"/frame_times.txt 2>/dev/null || true

# 3) 统计
echo "DEST=$DEST"
echo "images=$(ls "$DEST/images" 2>/dev/null | wc -l)"
echo "work_size=$(du -sh "$WORK" 2>/dev/null | cut -f1)"
echo "dest_size=$(du -sh "$DEST" 2>/dev/null | cut -f1)"

# 4) 校验 md 内图片引用是否存在（传入第一个参数为 md 路径时）
if [ -f "$DEST/index.md" ]; then
  echo "--- 图片引用校验 ---"
  grep -o 'images/[^)]*' "$DEST/index.md" | while read -r p; do
    [ -f "$DEST/$p" ] && echo "OK   $p" || echo "缺失 $p"
  done
fi
echo "ASSEMBLED $NAME"
