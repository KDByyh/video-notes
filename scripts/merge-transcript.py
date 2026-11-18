#!/usr/bin/env python3
"""merge-transcript.py —— 把逐句转写合并成"每 N 秒一行"的可读稿，并套用术语表。

没有 ASR 也能用：对已有的 transcript.txt / transcript.srt 做后处理。

用法:
  python merge-transcript.py IN.txt --out OUT.md [--window 25] [--glossary PATH]
  python merge-transcript.py IN.srt --out OUT.md --window 20

为什么需要它：
  逐句稿动辄四五千行，模型要花十几分钟在脑内拼句子；
  按 20~30 秒合并后行数掉一个数量级，信息密度几乎不变。
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

DEFAULT_GLOSSARY = Path(__file__).resolve().parent.parent / "references" / "glossary.md"

LINE_TXT = re.compile(r"^\[(\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)\]\s*(.*)$")
LINE_SRT = re.compile(
    r"^(\d+):(\d+):(\d+)[,.]\d+\s*-->\s*(\d+):(\d+):(\d+)[,.]\d+$")


def load_glossary(path: Path | None) -> list[tuple[str, str]]:
    if not path or not path.exists():
        return []
    pairs = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r"^(.*?)\s*=>\s*(.*)$", line)
        if m and m.group(1).strip() and m.group(2).strip():
            pairs.append((m.group(1).strip(), m.group(2).strip()))
    pairs.sort(key=lambda p: len(p[0]), reverse=True)
    return pairs


def apply_glossary(text: str, pairs) -> str:
    for wrong, right in pairs:
        if re.fullmatch(r"[A-Za-z0-9 ._+-]+", wrong):
            text = re.sub(rf"(?<![A-Za-z0-9]){re.escape(wrong)}(?![A-Za-z0-9])", right, text, flags=re.I)
        else:
            text = text.replace(wrong, right)
    return text


def parse_txt(path: Path):
    rows = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        m = LINE_TXT.match(line.strip())
        if m:
            rows.append((float(m.group(1)), float(m.group(2)), m.group(3).strip()))
    return rows


def parse_srt(path: Path):
    rows, start, buf = [], None, []
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        m = LINE_SRT.match(line)
        if m:
            start = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3))
            end = int(m.group(4)) * 3600 + int(m.group(5)) * 60 + int(m.group(6))
            buf = []
            continue
        if start is not None and line and not line.isdigit():
            buf.append(line)
        elif start is not None and not line and buf:
            rows.append((float(start), float(end), "".join(buf)))
            start = None
        elif start is not None and line.isdigit() and buf:
            rows.append((float(start), float(end), "".join(buf)))
    return rows


def clock(sec: float) -> str:
    m, s = divmod(int(sec), 60)
    return f"{m:02d}:{s:02d}"


def build(rows, window: int, pairs, title: str) -> str:
    out = [f"# {title}", "", f"> 每 {window} 秒合并一行；术语表已套用。", ""]
    if not rows:
        return "\n".join(out) + "\n(无内容)\n"
    buf, start = [], rows[0][0]
    for a, b, t in rows:
        t = apply_glossary(t, pairs)
        if a - start >= window and buf:
            out.append(f"[{clock(start)}] " + join(buf))
            buf, start = [], a
        buf.append(t)
    if buf:
        out.append(f"[{clock(start)}] " + join(buf))
    return "\n".join(out) + "\n"


def join(parts) -> str:
    s = ""
    for p in parts:
        p = p.strip()
        if not p:
            continue
        s += p if p[-1] in "。！？，、；：）】" else p + "，"
    return s


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("source", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--window", type=int, default=25)
    ap.add_argument("--glossary", type=Path, default=DEFAULT_GLOSSARY)
    ap.add_argument("--title", default="合并稿")
    a = ap.parse_args()

    rows = parse_srt(a.source) if a.source.suffix.lower() == ".srt" else parse_txt(a.source)
    pairs = load_glossary(a.glossary)
    text = build(rows, a.window, pairs, a.title)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(text, encoding="utf-8")

    lines = text.count("\n")
    print(f"输入 {len(rows)} 句 → 输出 {max(lines - 4, 0)} 行（窗口 {a.window}s），"
          f"术语 {len(pairs)} 条 → {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
