#!/usr/bin/env bash
# crop-zoom.sh —— 把截图里的公式/代码区域裁出来放大，让小字变成能读的字
#
# 为什么需要：1920 宽整帧里，一个下标可能只有 10 像素高，模型和你都只能猜。
# 裁到公式区域再 2~3 倍 lanczos 放大，等于把有效分辨率提上去，不改原始证据。
#
# 用法:
#   crop-zoom.sh IN.jpg OUT.jpg X Y W H [SCALE]     裁指定矩形并放大（默认 2×）
#   crop-zoom.sh IN.jpg OUTDIR --quadrants [SCALE]  切成 2×2 四块，各放大（找公式用）
#   crop-zoom.sh IN.jpg --info                      打印尺寸并给出四块的坐标
set -euo pipefail

IN="${1:?用法: crop-zoom.sh IN.jpg OUT.jpg X Y W H [SCALE] | IN.jpg OUTDIR --quadrants}"
shift || true

info() {
  read -r W H < <(ffprobe -v error -select_streams v:0 -show_entries stream=width,height \
    -of csv=p=0 "$IN" | tr ',' ' ')
  echo "源 ${W}x${H}"
  echo "四块坐标（x y w h）："
  echo "  TL 0 0 $((W / 2)) $((H / 2))"
  echo "  TR $((W / 2)) 0 $((W / 2)) $((H / 2))"
  echo "  BL 0 $((H / 2)) $((W / 2)) $((H / 2))"
  echo "  BR $((W / 2)) $((H / 2)) $((W / 2)) $((H / 2))"
}

if [ "${1:-}" = "--info" ]; then
  info
  exit 0
fi

read -r W H < <(ffprobe -v error -select_streams v:0 -show_entries stream=width,height \
  -of csv=p=0 "$IN" | tr ',' ' ')
[ -n "${W:-}" ] || { echo "读不到尺寸：$IN" >&2; exit 1; }

if [ "${2:-}" = "--quadrants" ]; then
  OUTDIR="$1"
  SCALE="${3:-2}"
  mkdir -p "$OUTDIR"
  hw=$((W / 2)); hh=$((H / 2))
  i=0
  for pos in "0 0" "$hw 0" "0 $hh" "$hw $hh"; do
    set -- $pos
    i=$((i + 1))
    ffmpeg -hide_banner -loglevel error -y -i "$IN" \
      -vf "crop=$hw:$hh:$1:$2,scale=iw*${SCALE}:-1:flags=lanczos" -q:v 2 \
      "$OUTDIR/q$i.jpg"
  done
  echo "OK  $OUTDIR/q1..q4.jpg（各 ${hw}x${hh} → ×${SCALE}）"
  exit 0
fi

OUT="$1"
X="${2:?缺少 X}"; Y="${3:?缺少 Y}"; CW="${4:?缺少 W}"; CH="${5:?缺少 H}"
SCALE="${6:-2}"
# 越界保护：裁切框不能超出画面
[ $((X + CW)) -le "$W" ] || { echo "裁切框超出宽度（X+W=$((X + CW)) > $W）" >&2; exit 1; }
[ $((Y + CH)) -le "$H" ] || { echo "裁切框超出高度（Y+H=$((Y + CH)) > $H）" >&2; exit 1; }
ffmpeg -hide_banner -loglevel error -y -i "$IN" \
  -vf "crop=${CW}:${CH}:${X}:${Y},scale=iw*${SCALE}:-1:flags=lanczos" -q:v 2 "$OUT"
read -r OW OH < <(ffprobe -v error -select_streams v:0 -show_entries stream=width,height \
  -of csv=p=0 "$OUT" | tr ',' ' ')
echo "OK  $OUT  ${OW}x${OH}（原区域 ${CW}x${CH} @ ${X},${Y}，×${SCALE}）"
