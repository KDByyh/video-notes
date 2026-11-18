#!/usr/bin/env bash
# fetch-hd.sh —— 高清下载 + 智能抽帧 + 拼图 + 索引
# 用法: fetch-hd.sh URL OUT_DIR [EVERY] [WIDTH] [MODE]
#   EVERY  间隔秒数；auto（默认）= 按「时长 / MAXF」自动算，一次铺满全片
#   WIDTH  抽帧宽度（默认 1920；1280 够看清 UI，1920 认得出小字，640 会糊）
#   MODE   interval（默认，均匀采样）| scene（转场采样，长视频会被截断）
# 环境变量: MAXF 最大帧数（默认 48）KEEP_VIDEO=1 保留源视频
set -euo pipefail

URL="${1:?用法: fetch-hd.sh URL OUT_DIR [EVERY] [WIDTH] [MODE]}"
OUT="${2:?缺少 OUT_DIR}"
EVERY="${3:-auto}"
WIDTH="${4:-1920}"
MODE="${5:-interval}"
MAXF="${MAXF:-48}"

mkdir -p "$OUT/frames" "$OUT/sheets"
cd "$OUT"

echo "[1/5] 下载 ≤1080P 视频流"
yt-dlp -f "bv*[height<=1080]+ba/b" --no-warnings --merge-output-format mp4 \
  -o "video.%(ext)s" "$URL" 2>&1 | tail -3

SRC="video.mp4"
[ -f "$SRC" ] || SRC="$(ls video.* 2>/dev/null | head -1)"
[ -f "$SRC" ] || { echo "下载失败：没有产出视频文件" >&2; exit 1; }

echo "[2/5] 分辨率自检"
read -r VW VH < <(ffprobe -v error -select_streams v:0 \
  -show_entries stream=width,height -of csv=p=0 "$SRC" | tr ',' ' ')
DUR=$(ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 "$SRC")
echo "      源 ${VW}x${VH}，时长 ${DUR%.*}s"
if [ "${VW:-0}" -lt 1280 ]; then
  echo "      ⚠ 源宽度 < 1280，登录态或大会员限制；先用 --cookies-from-browser 再试" >&2
fi

echo "[3/5] 抽帧（mode=$MODE width=$WIDTH max=$MAXF）"
# EVERY=auto 时按「时长 / 上限帧数」自动定间隔，保证一次就铺满全片、不会因帧数打满被截断
if [ "$MODE" != "scene" ] && { [ "$EVERY" = "auto" ] || [ -z "$EVERY" ]; }; then
  EVERY=$(awk -v d="${DUR:-0}" -v m="$MAXF" 'BEGIN{ if (m<1) m=48; if (d<1) {print 20} else {v=int(d/m); if (v<1) v=1; print v} }')
  echo "      自动间隔 ${EVERY}s（时长 ${DUR%.*}s / 上限 ${MAXF} 帧）"
fi
rm -f frames/f_*.jpg
if [ "$MODE" = "scene" ]; then
  # 纯 scene 检测对录屏太稀疏（静止画面无变化点，报告页可能整个漏掉）。
  # 用「场景变化 或 每 GAP 秒保底一帧」的合并表达式。
  GAP="${GAP:-90}"
  FR=$(ffprobe -v error -select_streams v:0 -show_entries stream=r_frame_rate \
        -of default=nw=1:nk=1 "$SRC" | awk -F/ '{printf "%d", ($2?$1/$2:$1)}')
  FR=${FR:-30}
  STEP=$(( FR * GAP ))
  echo "      帧率 ${FR}fps，保底间隔 ${GAP}s（每 ${STEP} 帧一帧）"
  ffmpeg -hide_banner -loglevel info -y -i "$SRC" \
    -vf "select='gt(scene,0.15)+not(mod(n,${STEP}))',showinfo,scale=${WIDTH}:-2" \
    -vsync vfr -frames:v "$MAXF" -q:v 2 frames/f_%05d.jpg 2> showinfo.log
  grep -o 'pts_time:[0-9.]*' showinfo.log | cut -d: -f2 > frame_times.txt || true
else
  ffmpeg -hide_banner -loglevel error -y -i "$SRC" \
    -vf "fps=1/${EVERY},scale=${WIDTH}:-2" \
    -frames:v "$MAXF" -q:v 2 frames/f_%05d.jpg
  : > frame_times.txt
fi

echo "[4/5] 生成索引"
COUNT=$(ls frames/f_*.jpg 2>/dev/null | wc -l)
if [ "$MODE" = "scene" ] && [ "$COUNT" -ge "$MAXF" ]; then
  echo "      ⚠ scene 模式帧数打满 MAXF=$MAXF：ffmpeg 按时间顺序截断，长视频只覆盖前段。" >&2
  echo "        改用 MODE=interval EVERY=auto，会按 时长/MAXF 自动铺满整片。" >&2
fi
: > frames_index.txt
printf '# frames: width=%s mode=%s count=%s\n# time = video-relative mm:ss\n' \
  "$WIDTH" "$MODE" "$(ls frames/f_*.jpg 2>/dev/null | wc -l)" >> frames_index.txt
i=0
for f in frames/f_*.jpg; do
  [ -e "$f" ] || continue
  i=$((i + 1))
  if [ "$MODE" = "scene" ]; then
    t=$(sed -n "${i}p" frame_times.txt)
  else
    t=$(( (i - 1) * EVERY ))
  fi
  t=${t:-0}
  mm=$(( ${t%.*} / 60 )); ss=$(( ${t%.*} % 60 ))
  printf '%s\t%02d:%02d\n' "$(basename "$f")" "$mm" "$ss" >> frames_index.txt
done

echo "[5/5] 拼图 4×4（每格 480 宽）"
rm -f sheets/sheet_*.jpg
ffmpeg -hide_banner -loglevel error -y -framerate 1 -i frames/f_%05d.jpg \
  -vf "scale=480:270:force_original_aspect_ratio=decrease,pad=480:270:(ow-iw)/2:(oh-ih)/2,tile=4x4" \
  -q:v 2 sheets/sheet_%03d.jpg 2>/dev/null || echo "      （帧数不足 16，跳过拼图）"

: > sheets_index.txt
printf '# sheets: cell=480x270 grid=4x4\n# read sheets first, then re-read single frames for small text\n' >> sheets_index.txt
n=0
for s in sheets/sheet_*.jpg; do
  [ -e "$s" ] || continue
  n=$((n + 1))
  start=$(( (n - 1) * 16 ))
  cell=0
  echo "== $(basename "$s") ==" >> sheets_index.txt
  while [ "$cell" -lt 16 ]; do
    idx=$((start + cell + 1))
    line=$(sed -n "$((idx + 2))p" frames_index.txt)
    [ -n "$line" ] && printf '  r%dc%d  %s\n' $((cell / 4 + 1)) $((cell % 4 + 1)) "$line" >> sheets_index.txt
    cell=$((cell + 1))
  done
done

if [ "${KEEP_VIDEO:-0}" != "1" ]; then
  rm -f "$SRC" video.f*.mp4 video.f*.m4a
  echo "      （已删除源视频，KEEP_VIDEO=1 可保留）"
fi

echo "READY  out=$OUT  frames=$(ls frames/f_*.jpg 2>/dev/null | wc -l)  sheets=$(ls sheets/sheet_*.jpg 2>/dev/null | wc -l)"
