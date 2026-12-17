#!/usr/bin/env bash
# fetch-hd.sh —— 高清下载 + 智能抽帧 + 拼图 + 索引
# 用法: fetch-hd.sh URL OUT_DIR [EVERY] [WIDTH] [MODE]
#   EVERY  间隔秒数；auto（默认）= 按「时长 / MAXF」自动算，一次铺满全片
#   WIDTH  抽帧宽度（默认 1920；1280 够看清 UI，1920 认得出小字，640 会糊）
#   MODE   interval（默认，均匀采样）| scene（转场采样，长视频会被截断）| stable（稳定帧，数学/代码用）
# 环境变量: MAXF 最大帧数（默认 48）KEEP_VIDEO=1 保留源视频
#           SETTLE 稳定帧的定格延迟秒数（默认 3）；SCENE_T 版面变化阈值（默认 0.004）
#           STABLE_DIFF 判"已定格"的像素差阈值（默认 2.0，调大更宽松）
set -euo pipefail

# 退出码：0 正常 / 2 依赖缺失 / 3 需用户决策（低分辨率等，禁自降级）/ 4 素材不足
die() { echo "[fetch] $2" >&2; exit "$1"; }
for bin in yt-dlp ffmpeg ffprobe; do
  command -v "$bin" >/dev/null 2>&1 || die 2 "缺少 $bin，先装上再来（见 README 依赖表）"
done

HERE="$(cd "$(dirname "$0")" && pwd)"
source "$HERE/runtime.sh"
URL="${1:?用法: fetch-hd.sh URL OUT_DIR [EVERY] [WIDTH] [MODE]}"
OUT="${2:?缺少 OUT_DIR}"
EVERY="${3:-auto}"
WIDTH="${4:-1920}"
MODE="${5:-interval}"
MAXF="${MAXF:-48}"
if [[ -n "${PLAN:-}" ]]; then
  read -r EVERY WIDTH MODE MAXF < <("$PY" -c '
import json,sys
e=json.load(open(sys.argv[1],encoding="utf8"))["extract"]
print(e["every"],e["width"],e["mode"],e["maxf"])' "$PLAN")
fi
if [[ "$MODE" == stable ]]; then "$PY" -c "from PIL import Image" || die 2 "stable 需要 Pillow"; fi

task() { "$PY" "$HERE/task.py" "$@"; }
task init "$OUT"
if [[ -n "${PLAN:-}" ]]; then cp "$PLAN" "$OUT/plan.json"; fi
OUT="$(cd "$OUT" && pwd)"
cd "$OUT"
trap 'task cleanup "$OUT" || echo "[WARN] 清理失败" >&2' EXIT
trap 'exit 130' INT TERM HUP
mkdir sheets
if [ "$MODE" != stable ]; then mkdir frames; fi
echo "[1/5] 下载 ≤1080P 视频流"
SRC=$(yt-dlp --ignore-config --no-playlist --no-overwrites --print after_move:filepath \
  -f "bv*[height<=1080]+ba/b" --merge-output-format mp4 -o "video.%(ext)s" -- "$URL")
task record "$OUT" "$SRC" download "${KEEP_VIDEO:-0}"

echo "[2/5] 分辨率自检"
read -r VW VH < <(ffprobe -v error -select_streams v:0 \
  -show_entries stream=width,height -of csv=p=0 "$SRC" | tr ',' ' ')
DUR=$(ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 "$SRC")
echo "      源 ${VW}x${VH}，时长 ${DUR%.*}s"
[ -n "${VW:-}" ] || die 4 "读不到视频流（可能只有音频或文件损坏）"
awk -v d="${DUR:-0}" 'BEGIN{exit !(d>3)}' || die 4 "视频时长 ${DUR:-0}s 异常，先确认下到的是正片"
if [ "${VW:-0}" -lt 1280 ]; then
  if [ "${ALLOW_LOWRES:-0}" = "1" ]; then
    echo "      ⚠ 源宽度 ${VW} < 1280，已按 ALLOW_LOWRES=1 继续（小字可能认不出）" >&2
  else
    echo "[fetch] 源仅 ${VW}x${VH}，低于 1280，抽出来小字必糊。" >&2
    echo "[fetch] 处理：① 加 --cookies-from-browser edge 重取 ② 或 ALLOW_LOWRES=1 接受降质。" >&2

    exit 3
  fi
fi

# 来源留档：没有它就无法在删掉视频后补图（见 refetch.sh）
# PYTHONIOENCODING 必须设，否则 Windows 上 yt-dlp 会把中文标题按 GBK 吐出来变乱码
TITLE=$(PYTHONIOENCODING=utf-8 yt-dlp --ignore-config --no-playlist --skip-download --no-warnings \
  --print "%(title)s" -- "$URL" 2>/dev/null || true)
"$PY" - "$OUT" "$URL" "$SRC" "$TITLE" "$MODE" "$WIDTH" <<'PY'
import datetime, json, subprocess, sys
out, url, src, title, mode, width = sys.argv[1:7]

def probe(args):
    return subprocess.run(["ffprobe", "-v", "error", *args],
                          capture_output=True, text=True).stdout.strip()

info = {
    "url": url,
    "title": title,
    "bvid": (url.split("/video/")[1].split("/")[0].split("?")[0]
             if "/video/" in url else ""),
    "width": probe(["-select_streams", "v:0", "-show_entries", "stream=width",
                    "-of", "csv=p=0", src]),
    "height": probe(["-select_streams", "v:0", "-show_entries", "stream=height",
                     "-of", "csv=p=0", src]),
    "duration": probe(["-show_entries", "format=duration",
                       "-of", "default=nw=1:nk=1", src]),
    "frame_width": width,
    "mode": mode,
    "fetched_at": datetime.datetime.now().isoformat(timespec="seconds"),
}
with open(f"{out}/source.json", "w", encoding="utf-8") as f:
    json.dump(info, f, ensure_ascii=False, indent=2)
print(f"      source.json: {info['bvid'] or 'n/a'} · {info['width']}x{info['height']}")
PY

echo "[3/5] 抽帧（mode=$MODE width=$WIDTH max=$MAXF）"
# EVERY=auto 时按「时长 / 上限帧数」自动定间隔，保证一次就铺满全片、不会因帧数打满被截断
if [ "$MODE" != "scene" ] && { [ "$EVERY" = "auto" ] || [ -z "$EVERY" ]; }; then
  EVERY=$(awk -v d="${DUR:-0}" -v m="$MAXF" 'BEGIN{ if (m<1) m=48; if (d<1) {print 20} else {v=int(d/m); if (v<1) v=1; print v} }')
  echo "      自动间隔 ${EVERY}s（时长 ${DUR%.*}s / 上限 ${MAXF} 帧）"
fi
if [ "$MODE" = "scene" ]; then
  # 纯 scene 检测对录屏太稀疏（静止画面无变化点，报告页可能整个漏掉）。
  # 用「场景变化 或 每 GAP 秒保底一帧」的合并表达式。
  GAP="${GAP:-90}"
  FR=$(ffprobe -v error -select_streams v:0 -show_entries stream=r_frame_rate \
        -of default=nw=1:nk=1 "$SRC" | awk -F/ '{printf "%d", ($2?$1/$2:$1)}')
  FR=${FR:-30}
  STEP=$(( FR * GAP ))
  echo "      帧率 ${FR}fps，保底间隔 ${GAP}s（每 ${STEP} 帧一帧）"
  ffmpeg -hide_banner -loglevel info -n -i "$SRC" \
    -vf "select='gt(scene,0.15)+not(mod(n,${STEP}))',showinfo,scale=${WIDTH}:-2" \
    -vsync vfr -frames:v "$MAXF" -q:v 2 frames/f_%05d.jpg 2> showinfo.log
  grep -o 'pts_time:[0-9.]*' showinfo.log | cut -d: -f2 > frame_times.txt || true
elif [ "$MODE" = "stable" ]; then
  # 稳定帧模式：scene 找版面变化 → 在变化点之后 SETTLE 秒取帧 → 再对比相邻两帧确认已定格。
  # 数学板书、公式推导、代码演示必须用这个模式（interval 抽到的是写一半的中间态）。
  SETTLE="${SETTLE:-3}"
  SCENE_T="${SCENE_T:-0.004}"

  echo "      稳定帧检测（SETTLE=${SETTLE}s SCENE_T=${SCENE_T}）…"
  "$PY" "$HERE/extract-stable.py" "$SRC" "$OUT" \
    --width "$WIDTH" --maxf "$MAXF" --settle "$SETTLE" --scene "$SCENE_T" \
    --stable-diff "${STABLE_DIFF:-2.0}" 2>&1 | sed 's/^/      /'

else
  # showinfo 让每帧的真实 pts_time 落到 frame_times.txt，索引不再靠 (i-1)*EVERY 反推
  ffmpeg -hide_banner -loglevel info -n -i "$SRC" \
    -vf "fps=1/${EVERY},scale=${WIDTH}:-2,showinfo" \
    -frames:v "$MAXF" -q:v 2 frames/f_%05d.jpg 2> showinfo.log
  grep -o 'pts_time:[0-9.]*' showinfo.log | cut -d: -f2 > frame_times.txt || true
fi

echo "[4/5] 生成索引"
COUNT=$(ls frames/f_*.jpg 2>/dev/null | wc -l)
if [ "$MODE" = "scene" ] && [ "$COUNT" -ge "$MAXF" ]; then
  echo "      ⚠ scene 模式帧数打满 MAXF=$MAXF：ffmpeg 按时间顺序截断，长视频只覆盖前段。" >&2
  echo "        改用 MODE=interval EVERY=auto，会按 时长/MAXF 自动铺满整片。" >&2
fi
: > frames_index.txt
printf '# frames: width=%s mode=%s count=%s\n# time = video-relative mm:ss (+ exact seconds)\n' \
  "$WIDTH" "$MODE" "$(ls frames/f_*.jpg 2>/dev/null | wc -l)" >> frames_index.txt
NFRAME=$(ls frames/f_*.jpg 2>/dev/null | wc -l)
NTIME=$(wc -l < frame_times.txt 2>/dev/null | tr -d ' ')
if [ "${NFRAME:-0}" != "${NTIME:-0}" ]; then
  die 4 "帧数 ${NFRAME} 与真实时间戳 ${NTIME} 不一致，索引可能错位（检查 showinfo.log）" >&2
fi
i=0
for f in frames/f_*.jpg; do
  [ -e "$f" ] || continue
  i=$((i + 1))
  t=$(sed -n "${i}p" frame_times.txt)
  [[ -n "$t" ]] || die 4 "缺失时间戳"
  mm=$(( ${t%.*} / 60 )); ss=$(( ${t%.*} % 60 ))
  printf '%s\t%02d:%02d\t%s\n' "$(basename "$f")" "$mm" "$ss" "$(printf '%.1f' "$t")" \
    >> frames_index.txt
done

echo "[5/5] 拼图 4×4（每格 480 宽）"

ffmpeg -hide_banner -loglevel error -n -framerate 1 -i frames/f_%05d.jpg \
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

task outputs "$OUT"
if [ -f showinfo.log ]; then task record "$OUT" showinfo.log log 0; fi
echo "READY  out=$OUT  frames=$(ls frames/f_*.jpg 2>/dev/null | wc -l)  sheets=$(ls sheets/sheet_*.jpg 2>/dev/null | wc -l)"
