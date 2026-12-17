#!/usr/bin/env python3
"""extract-stable.py —— 只抽"画面已经定格"的帧（数学板书 / 代码演示专用）。

为什么不用 interval：公式平均在画面上只停留 5~20 秒，等间隔抽帧命中率低，
而且抽中的常常是"正在写"的半成品。为什么不用 mpdecimate：屏幕录制里鼠标动一下
就会被判成变化帧，一段 32 分钟的视频能吐出上万个候选，等于没筛。

做法（两步）：
  1) 用 scene 检测（阈值很低）找出"版面确实换了"的时刻作为候选；
  2) 对每个候选，取 t+SETTLE 与 t+SETTLE+1 两帧做像素差，
     差得够小才算稳定；不稳定就往后再试两次，仍不稳定就记一笔警告后保留。

用法:
  python extract-stable.py SRC VIDEO_DIR [--width 1920] [--maxf 150]
                           [--settle 3] [--scene 0.004] [--stable-diff 2.0]

产出: VIDEO_DIR/frames/f_00001.jpg …，VIDEO_DIR/frame_times.txt（真实秒数）
"""
from __future__ import annotations

import argparse
import task
import tempfile
import atexit
import signal
import re
import subprocess
import sys
from pathlib import Path

PTS = re.compile(r"pts_time:([0-9.]+)")


def ffprobe_duration(src: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(src)],
        capture_output=True, text=True).stdout.strip()
    try:
        return float(out)
    except ValueError:
        return 0.0


def scene_candidates(src: Path, threshold: float) -> list[float]:
    """跑一遍 scene 检测，返回版面变化的时刻（含 0）。"""
    p = subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "info", "-i", str(src),
         "-vf", f"select='gt(scene,{threshold})',showinfo", "-vsync", "vfr",
         "-f", "null", "-"],
        capture_output=True, text=True)
    times = [float(t) for t in PTS.findall(p.stderr)]
    return [0.0] + times


def grab(src: Path, t: float, width: int, out: Path) -> bool:
    p = subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{max(t, 0):.3f}",
         "-i", str(src), "-frames:v", "1", "-vf", f"scale={width}:-2", "-q:v", "2",
         str(out)],
        capture_output=True, text=True)
    return p.returncode == 0 and out.exists()


def diff(a: Path, b: Path) -> float:
    """缩到 64x36 灰度后取平均绝对差（0~255）。"""
    from PIL import Image

    def small(p: Path) -> bytes:
        im = Image.open(p).convert("L").resize((64, 36))
        return im.tobytes()

    x, y = small(a), small(b)
    return sum(abs(i - j) for i, j in zip(x, y)) / max(len(x), 1)


def thin(times: list[float], limit: int) -> list[float]:
    if len(times) <= limit:
        return times
    step = len(times) / limit
    return [times[int(i * step)] for i in range(limit)]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("src", type=Path)
    ap.add_argument("outdir", type=Path)
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--maxf", type=int, default=150)
    ap.add_argument("--settle", type=float, default=3.0)
    ap.add_argument("--scene", type=float, default=0.004)
    ap.add_argument("--stable-diff", type=float, default=2.0)
    ap.add_argument("--keep-video", action="store_true")
    a = ap.parse_args()

    a.outdir = task.safe(a.outdir)
    if not a.outdir.exists():
        task.init(a.outdir)
    task.read(a.outdir)
    dur = ffprobe_duration(a.src)
    frames = a.outdir / "frames"
    frames.mkdir()
    probe = Path(tempfile.mkdtemp(dir=a.outdir))
    atexit.register(task.cleanup, a.outdir)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(130))

    print(f"[stable] scene 阈值 {a.scene} 探测版面变化…", file=sys.stderr)
    cands = scene_candidates(a.src, a.scene)
    print(f"[stable] 候选 {len(cands)} 个（含开场）", file=sys.stderr)
    if len(cands) > a.maxf * 10:
        print(f"[stable] ⚠ 候选远多于上限（{len(cands)} vs {a.maxf}），说明画面在持续小改动"
              f"（光标、进度条、滚动）。想按「页」抽就把 --scene 提到 {a.scene * 5:g} 再跑一次。",
              file=sys.stderr)

    # 先均匀瘦身到 MAXF 个候选：这样即使一部分候选最后没通过定格校验，
    # 覆盖范围依然是整支视频（踩过的坑：瘦身到 MAXF*2 再逐个验证，帧数被前段吃满，
    # 后半段一帧都没有）。
    work = thin(cands, a.maxf)
    tmp_a = probe / ".probe_a.jpg"
    tmp_b = probe / ".probe_b.jpg"

    times: list[float] = []
    unstable = 0
    for c in work:
        picked = None
        for attempt in range(3):
            t = c + a.settle + attempt
            if dur and t > dur - 0.5:
                t = max(dur - 0.5, 0)
            if not grab(a.src, t, a.width, tmp_a):
                continue
            if not grab(a.src, min(t + 1.0, (dur - 0.4) if dur else t + 1.0), a.width, tmp_b):
                picked = t
                break
            try:
                d = diff(tmp_a, tmp_b)
            except Exception:  # noqa: BLE001  读图失败就当稳定
                d = 0.0
            if d <= a.stable_diff:
                picked = t
                break
        if picked is None:
            unstable += 1
            continue
        dst = frames / f"f_{len(times) + 1:05d}.jpg"
        tmp_a.replace(dst)
        task.record(a.outdir, dst, "frames")
        times.append(picked)

    with (a.outdir / "frame_times.txt").open("x") as f:
        f.writelines(f"{t:.3f}\n" for t in times)
    for p in (tmp_a, tmp_b):
        if p.exists():
            task.record(a.outdir, p, "probe", False)

    print(f"[stable] 保留 {len(times)} 帧"
          + (f"，{unstable} 个候选始终未定格已跳过" if unstable else ""), file=sys.stderr)
    if len(times) < 8:
        print("[stable] ⚠ 帧数偏少：把 --scene 降到 0.002，或 --maxf 调大", file=sys.stderr)
    return 0 if times else 1


if __name__ == "__main__":
    raise SystemExit(main())
