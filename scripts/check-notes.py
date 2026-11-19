#!/usr/bin/env python3
"""check-notes.py —— 笔记成品自检。只查规范里写死的东西，不做文风评价。

用法:
  python scripts/check-notes.py 视频总结/xxx/xxx-视频总结.md
  python scripts/check-notes.py NOTES.md --work WORK --min-img 10 --max-img 15 --json
  python scripts/check-notes.py NOTES.md --budget-log WORK/readlog.txt
退出码: 0 全过 / 1 有 FAIL / 2 用法错误
"""
from __future__ import annotations

import argparse
import json
import re
import struct
import sys
from pathlib import Path

IMG = re.compile(r"!\[[^\]]*\]\((images/[^)\s]+)\)")
CAPTION = re.compile(r"^\*(\d{2}):(\d{2})\s+(.+?)（(\d{3,4})P）\*$")
CITE = re.compile(r"（(画面|讲述)\s*(\d{1,2}:\d{2})）")
HEAD = re.compile(r"^(#{1,3})\s+(.+)$")
# 新命名 images/03-06-48-融资结构图.jpg；旧命名 images/03-融资结构图.jpg
NEW_NAME = re.compile(r"^images/(\d{2})-(\d{2})-(\d{2})-(\d{2})-.+\.jpg$")
OLD_NAME = re.compile(r"^images/\d{2}-.+\.jpg$")


def jpeg_size(p: Path):
    """无 Pillow 也能读 JPEG 宽高；不是 JPEG 返回 None。"""
    with p.open("rb") as f:
        if f.read(2) != b"\xff\xd8":
            return None
        while True:
            b = f.read(1)
            if not b:
                return None
            if b != b"\xff":
                continue
            m = f.read(1)
            while m == b"\xff":
                m = f.read(1)
            if not m:
                return None
            if m[0] in (0xC0, 0xC1, 0xC2):
                f.read(3)
                h, w = struct.unpack(">HH", f.read(4))
                return w, h
            ln = struct.unpack(">H", f.read(2))[0]
            f.seek(ln - 2, 1)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("note", type=Path)
    ap.add_argument("--work", type=Path, help="素材目录（查 frames_index.txt / 残留音视频）")
    ap.add_argument("--min-img", type=int, default=10)
    ap.add_argument("--max-img", type=int, default=15)
    ap.add_argument("--min-width", type=int, default=1280)
    ap.add_argument("--budget-log", type=Path, help="读图日志（每行 sheet N / frame N / crop N）")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    if not a.note.is_file():
        print(f"[FAIL] 找不到笔记：{a.note}", file=sys.stderr)
        return 2

    text = a.note.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    base = a.note.parent
    fails, warns, nums = [], [], {}

    # 1) 结构：一个 H1 标题 + 至少 3 个 H1/H2 小节（模板是「结论 → 主线 → 时间轴 → 数字 → 存疑」）
    heads = [m for m in (HEAD.match(l) for l in lines) if m]
    h1 = sum(1 for m in heads if len(m.group(1)) == 1)
    h12 = sum(1 for m in heads if len(m.group(1)) <= 2)
    nums["标题 H1/H2"] = f"{h1}/{h12}"
    if h1 < 1:
        fails.append("没有一级标题")
    if h12 < 4:
        fails.append(f"H1+H2 小节只有 {h12} 个，骨架没铺开（模板要求 ≥4）")

    # 2) 图片引用：存在 + 宽度 + 命名
    refs = IMG.findall(text)
    missing, narrow, oldname = [], [], []
    for r in refs:
        f = base / r
        if not f.is_file():
            missing.append(r)
            continue
        if OLD_NAME.match(r) and not NEW_NAME.match(r):
            oldname.append(r)
        size = jpeg_size(f)
        if size and size[0] < a.min_width:
            narrow.append(f"{r} ({size[0]}x{size[1]})")
    uniq = len(set(refs))
    nums["图片引用"] = len(refs)
    nums["图片去重"] = uniq
    if missing:
        fails.append(f"图片缺失 {len(missing)} 张：{missing[:5]}")
    if narrow:
        fails.append(f"图片宽度 <{a.min_width}：{narrow[:5]}")
    if len(set(refs)) != len(refs):
        warns.append("有图片被重复引用")
    if not (a.min_img <= uniq <= a.max_img):
        fails.append(f"图片数 {uniq} 不在 {a.min_img}~{a.max_img}")
    if oldname:
        warns.append(f"{len(oldname)} 张图用旧命名（无时间戳，无法 refetch 回取）：{oldname[:3]}")

    # 3) 图注格式：*06:48 内容（1080P）*
    caps = [m for m in (CAPTION.match(l.strip()) for l in lines) if m]
    nums["合规图注"] = len(caps)
    bad = [l.strip()[:40] for l in lines
           if l.strip().startswith("*") and l.strip().endswith("*")
           and not CAPTION.match(l.strip())]
    if bad:
        warns.append(f"斜体行里 {len(bad)} 条不像图注（格式 *mm:ss 内容（1080P）*）：{bad[:3]}")
    if len(caps) < uniq * 0.8:
        warns.append(f"图注 {len(caps)} 条 < 图片 {uniq} 张，可能有图无注")

    # 4) 图注时间必须真的落在抽帧索引里
    idx = (a.work or base) / "frames_index.txt"
    if idx.is_file():
        have = set()
        for l in idx.read_text(encoding="utf-8", errors="replace").splitlines():
            m = re.match(r"^f_\d+\.jpg\s+(\d{2}):(\d{2})", l.strip())
            if m:
                have.add(int(m.group(1)) * 60 + int(m.group(2)))
        off = [f"{m.group(1)}:{m.group(2)}" for m in caps
               if int(m.group(1)) * 60 + int(m.group(2)) not in have]
        if off:
            warns.append(f"图注时间不在帧索引内 {len(off)} 处：{off[:5]}")
        nums["索引帧数"] = len(have)
    else:
        warns.append("没找到 frames_index.txt，跳过时间轴一致性")

    # 5) 数字出处（启发式：只提示，不判死）
    nums["出处标记"] = len(CITE.findall(text))
    bare = []
    for l in lines:
        for m in re.finditer(r"(?<![\w.])\d+(?:\.\d+)?\s*(?:%|亿|万|美元|元|人|台|次)", l):
            if not CITE.search(l[max(0, m.start() - 30): m.end() + 30]):
                bare.append(m.group(0).strip())
    if bare:
        warns.append(f"{len(bare)} 个数字附近无（画面/讲述 mm:ss）：{bare[:5]}")

    # 6) 素材目录清理
    if a.work and a.work.is_dir():
        # refetch.mp4 是补图用的 720P 缓存，属于已知的临时文件
        junk = [f.name for f in a.work.rglob("*")
                if f.suffix.lower() in (".mp4", ".m4a") and f.name != "refetch.mp4"]
        if junk:
            fails.append(f"素材目录残留音视频 {len(junk)} 个：{junk[:3]}")
        if not (a.work / "source.json").is_file():
            warns.append("素材目录没有 source.json，补图(refetch)将不可用")

    # 7) 读图预算（可选）
    if a.budget_log and a.budget_log.is_file():
        log = a.budget_log.read_text(encoding="utf-8", errors="replace")
        sheets = len(re.findall(r"^\s*sheet\b", log, re.M))
        frames = len(re.findall(r"^\s*frame\b", log, re.M))
        crops = len(re.findall(r"^\s*crop\b", log, re.M))
        nums["读图 拼图/单帧/裁切"] = f"{sheets}/{frames}/{crops}"
        if sheets > 3:
            warns.append(f"拼图读了 {sheets} 张 > 预算 3")
        if frames > 6:
            warns.append(f"单帧读了 {frames} 张 > 预算 6")
        if crops > 4:
            warns.append(f"裁切读了 {crops} 张 > 预算 4")
        if sheets + frames + crops > 9:
            warns.append(f"总读图 {sheets + frames + crops} > 预算 9")

    nums["中文字数"] = len(re.findall(r"[\u4e00-\u9fff]", text))
    nums["存疑标记"] = text.count("存疑")

    ok = not fails
    if a.json:
        print(json.dumps({"ok": ok, "file": str(a.note), "numbers": nums,
                          "fails": fails, "warns": warns}, ensure_ascii=False, indent=2))
    else:
        for f in fails:
            print(f"[FAIL] {f}")
        for w in warns:
            print(f"[WARN] {w}")
        print("[check] " + " · ".join(f"{k} {v}" for k, v in nums.items()))
        print("PASS" if ok else f"FAIL（{len(fails)} 项）")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
