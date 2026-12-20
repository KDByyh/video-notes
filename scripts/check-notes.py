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
import quality
import metadata
import image_paths
import task
from plan import LIMITS
import json
import re
import sys
from pathlib import Path

CAPTION = re.compile(r"^\*(\d{2}):(\d{2})\s+(.+?)（(\d{1,4})P）\*$")
CITE = re.compile(r"（(画面|讲述)\s*(\d{1,2}:\d{2})）")
HEAD = re.compile(r"^(#{1,3})\s+(.+)$")
# 新命名 images/03-00-06-48-融资结构图.jpg；旧命名 images/03-融资结构图.jpg
OLD_NAME = re.compile(r"^images/\d{2}-.+\.jpg$")


def jpeg_size(p: Path):
    from PIL import Image
    try:
        with Image.open(p) as image:
            image.load()
            return image.size if image.format == "JPEG" else None
    except (OSError, ValueError, Image.DecompressionBombError):
        return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("note", type=Path)
    ap.add_argument("--work", type=Path, help="素材目录（查 frames_index.txt）")
    ap.add_argument("--min-img", type=int, default=10)
    ap.add_argument("--max-img", type=int, default=15)
    ap.add_argument("--min-width", type=int, default=1280)
    ap.add_argument("--budget-log", type=Path, help="读图日志（每行 sheet N / frame N / crop N）")
    ap.add_argument("--plan", type=Path)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    try:
        a.note = task.cli_path(a.note)
        if a.work:
            a.work = task.cli_path(a.work)
            if not a.work.is_dir():
                raise ValueError(f"工作目录不存在 {a.work}")
        if a.note.is_file():
            _, text = metadata.split(a.note.read_text(encoding="utf-8", errors="replace"))
        work = a.work or a.note.parent
        plan = task.cli_path(a.plan) if a.plan else task.safe(work/"plan.json")
        idx = task.safe(work/"frames_index.txt")
        if a.budget_log:
            a.budget_log = task.cli_path(a.budget_log)
    except (ValueError, OSError) as exc:
        if a.json:
            print(json.dumps(dict(ok=False, quality=dict(original_complete=False),
                                  file=str(a.note), numbers={}, fails=[str(exc)], warns=[]),
                             ensure_ascii=False))
        else:
            print(f"[FAIL] {exc}")
        return 1

    if not a.note.is_file():
        print(f"[FAIL] 找不到笔记：{a.note}", file=sys.stderr)
        return 2

    lines = list(image_paths.prose(text.splitlines()))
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
    refs = []
    sizes, config, captions = {}, {}, {}
    pending = None
    for line in lines:
        try:
            found = list(image_paths.references(line, base))
        except ValueError as exc:
            fails.append(str(exc))
            pending = None
            continue
        if found:
            refs.extend(found)
            pending = found[-1]
        elif pending and (cap := CAPTION.match(line.strip())):
            captions[pending] = cap
            pending = None
        elif line.strip():
            pending = None
    missing, narrow, oldname = [], [], []
    for r in refs:
        f = base / r
        if not f.is_file():
            missing.append(r)
            continue
        if OLD_NAME.match(r) and not image_paths.STAMP.fullmatch(r):
            oldname.append(r)
        size = jpeg_size(f)
        if not size:
            fails.append(f"图片无法解码或尺寸未知 {r}")
        else:
            sizes[r] = size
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
    if a.plan or plan.exists():
        config = json.loads(plan.read_text(encoding="utf8"))
        images = config["images"]
        a.min_img, a.max_img = images["min"], images["max"]
        nums["计划目标"] = images["target"]
        if uniq < images["target"] and not images["reason"].strip():
            fails.append(f"图片数 {uniq} 少于目标 {images['target']}，请在计划记录原因")
        if a.work and not a.budget_log:
            a.budget_log = a.work/"readlog.txt"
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
    zero_images = config.get("images", {}).get("max") == 0 and not refs and not caps
    if idx.is_file():
        have = set()
        frame_count = 0
        for l in idx.read_text(encoding="utf-8", errors="replace").splitlines():
            m = re.match(r"^f_\d+\.jpg\s+(\d{2}):(\d{2})", l.strip())
            if m:
                frame_count += 1
                have.add(int(m.group(1)) * 60 + int(m.group(2)))
        off = [f"{m.group(1)}:{m.group(2)}" for m in caps
               if int(m.group(1)) * 60 + int(m.group(2)) not in have]
        if off:
            warns.append(f"图注时间不在帧索引内 {len(off)} 处：{off[:5]}")
        nums["索引帧数"] = frame_count
    elif not zero_images:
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

    benchmark = config.get("benchmark") == "b5-excel"
    if benchmark:
        source = quality.load((a.work or base)/"source.json")
        if (config.get("kind") != "tutorial" or config.get("delivery", {}).get("choice") != "original"
                or source.get("url") != "https://www.bilibili.com/video/BV1LhjozjEqS/?p=1"
                or source.get("part") != 1):
            fails.append("B5 标杆仅限指定 Excel 教程第 1 P")
        nums["读图策略"] = "B5 Excel 标杆"
        if not a.budget_log:
            fails.append("B5 缺少读图日志，请提供 --budget-log")
    if a.budget_log:
        if not a.budget_log.is_file() or a.budget_log.is_symlink():
            fails.append("缺少读图日志")
        else:
            lines_read = a.budget_log.read_text(encoding="utf8").splitlines()
            counts = dict(sheet=0, frame=0, crop=0)
            for number, line in enumerate(lines_read,1):
                fields = line.split()
                if len(fields) < 2 or fields[0] not in counts:
                    fails.append(f"读图日志第 {number} 行无效")
                    continue
                counts[fields[0]] += 1
            if benchmark and not lines_read:
                fails.append("B5 读图日志为空")
            nums["读图 拼图/单帧/裁切"] = "/".join(map(str, counts.values()))
            counts["total"] = sum(counts.values())
            nums["读图总数"] = counts["total"]
            nums["超额次数"] = {k:max(0,n-LIMITS[k]) for k,n in counts.items()}
            for k,label in zip(counts, ("拼图","单帧","裁切","总读图")):
                if counts[k] > LIMITS[k]:
                    (warns if benchmark else fails).append(
                        f"{label} {counts[k]} > 预算 {LIMITS[k]}，超额 {counts[k]-LIMITS[k]}")

    nums["中文字数"] = len(re.findall(r"[\u4e00-\u9fff]", text))
    nums["存疑标记"] = text.count("存疑")

    try:
        report = quality.assess(base, a.work or base, config, sizes, captions, fails)
    except (ValueError, TypeError, KeyError, OSError, IndexError, AttributeError):
        fails.append("画质记录损坏")
        report = {"original_complete": False}
    ok = not fails
    if a.json:
        print(json.dumps({"ok": ok, "quality": report, "file": str(a.note), "numbers": nums,
                          "fails": fails, "warns": warns}, ensure_ascii=False, indent=2))
    else:
        for f in fails:
            print(f"[FAIL] {f}")
        for w in warns:
            print(f"[WARN] {w}")
        print("[check] " + " · ".join(f"{k} {v}" for k, v in nums.items()))
        print("文件 PASS" if ok else f"文件 FAIL（{len(fails)} 项）")
        if zero_images and "images" in report:
            state = "满足" if report["original_complete"] else "未确认"
            print(f"[画质] 零图计划 · 未核实画面 · {report['choice']} · 原目标{state}")
        elif "images" in report:
            levels = sorted({str(i["native"][1])+"P" if i["native"] else "未知" for i in report["images"]})
            state = {True:"达标",False:"未达标",None:"未知"}[report["target_met"]]
            print(f"[画质] 源 {','.join(levels) or '无图'} · 放大 {sum(bool(i['upscaled']) for i in report['images'])} 张"
                  f" · 请求 {report['requested_height']}P {state} · 画面{'已核实' if report['verified'] else '未核实'}"
                  f" · {report['choice']} · 原目标{'满足' if report['original_complete'] else '未确认'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
