#!/usr/bin/env python3
"""pick-images.py —— 把抽好的帧按「序号-时-分-秒-slug」拷进产物目录。

命名规则（Windows 安全，不用冒号）：
    images/03-00-06-48-融资结构图.jpg
           序号 时 分 秒  内容 slug

序号保住人读顺序；时间戳让 refetch.sh 能只看文件名就反解出取帧时刻。

用法:
  python pick-images.py WORK DEST f_00009=融资结构图 f_00016=能力竞速
  python pick-images.py WORK DEST --list           # 列出可用帧与时间
  python pick-images.py WORK DEST f_00009=融资 --width 1920
"""
from __future__ import annotations

import argparse
import re
import task
import image_paths
import quality
import sys
from pathlib import Path

ROW = re.compile(r"^(f_\d+\.jpg)\s+(\d{2}):(\d{2})(?:\s+([\d.]+))?")


def load_index(work: Path) -> dict[str, tuple[int, int, float]]:
    """f_00009.jpg -> (mm, ss, exact_seconds)"""
    idx = task.safe(work / "frames_index.txt")
    if not idx.is_file():
        sys.exit(f"找不到 {idx}（先跑 fetch-hd.sh）")
    out = {}
    for line in idx.read_text(encoding="utf-8", errors="replace").splitlines():
        m = ROW.match(line.strip())
        if not m:
            continue
        name, mm, ss = m.group(1), int(m.group(2)), int(m.group(3))
        exact = float(m.group(4)) if m.group(4) else mm * 60 + ss
        out[name] = (mm, ss, exact)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("work", type=Path)
    ap.add_argument("dest", type=Path)
    ap.add_argument("picks", nargs="*", help="f_00009=融资结构图")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--width", type=int, default=1920, help="期望宽度，低于则警告")
    a = ap.parse_args()

    a.work, a.dest = map(task.cli_path, (a.work, a.dest))
    index = load_index(a.work)
    if a.list or not a.picks:
        for name, (mm, ss, _) in sorted(index.items()):
            print(f"{name}\t{mm:02d}:{ss:02d}")
        return 0

    task.check(task.safe(a.work), task.safe(a.dest))
    imgs = a.dest / "images"
    imgs.mkdir(parents=True, exist_ok=True)
    source = quality.load(a.work/"source.json")
    reserved = quality.load(a.dest/"images.json")
    if not isinstance(reserved, dict):
        sys.exit("images.json 应为逐图记录对象，请先修复")
    n = 0
    for item in a.picks:
        if "=" not in item:
            sys.exit(f"格式应为 f_00009=slug，收到：{item}")
        frame, slug = item.split("=", 1)
        if not frame.endswith(".jpg"):
            frame += ".jpg"
        if frame not in index:
            sys.exit(f"索引里没有 {frame}")
        src = task.safe(a.work / "frames" / frame)
        if not src.is_file():
            sys.exit(f"帧文件不存在：{src}")
        mm, ss, exact = index[frame]
        label = slug.strip() or "帧"
        slug = image_paths.slug(label)
        n += 1
        # 命名必须带 时-分-秒，refetch.sh 才能只靠文件名反解取帧时刻
        # 用截断而不是四舍五入：与 frames_index.txt 的 mm:ss 完全一致，
        # 否则 387.6s 会写成 06:28 而索引是 06:27，图注和索引对不上
        sec = int(exact)
        h, rem = divmod(sec, 3600)
        m, s2 = divmod(rem, 60)
        dst = imgs / f"{n:02d}-{h:02d}-{m:02d}-{s2:02d}-{slug}.jpg"
        stem = dst.stem
        suffix = 1
        while dst.exists() or dst.relative_to(a.dest).as_posix() in reserved:
            suffix += 1
            dst = imgs / f"{stem}-{suffix}.jpg"
        with dst.open("xb") as f:
            f.write(src.read_bytes())
        quality.record(a.dest, dst, source, exact, label)
        print(f"{frame} ({mm:02d}:{ss:02d}) -> {dst.relative_to(a.dest)}")

    # 宽度自检
    try:
        from PIL import Image
        narrow = [(p.name, Image.open(p).size) for p in sorted(imgs.glob("*.jpg"))
                  if Image.open(p).size[0] < 1280]
        if narrow:
            print(f"[WARN] {len(narrow)} 张宽 <1280：{narrow[:3]}", file=sys.stderr)
    except ImportError:
        pass
    print(f"OK  {n} 张已放入 {imgs}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError) as exc:
        sys.exit(f"[FAIL] {exc}")
