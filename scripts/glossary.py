"""glossary.py —— 术语表读取与替换（transcribe.py 与 merge-transcript.py 共用）。

术语表格式：`错 => 对`，一行一条，`## 二级标题` 分节。
`load_glossary(path, domain)`：
  - domain=None → 全量套用（向后兼容）
  - domain="数学" → 「通用」节 + 标题含「数学」的节
长词优先，避免 `Gate` 抢先吃掉 `Gate Hub`。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

COMMON_HEADING = "通用"


def load_glossary(path: Path | None, domain: str | None = None) -> list[tuple[str, str]]:
    if not path or not path.exists():
        return []

    sections: dict[str, list[tuple[str, str]]] = {}
    heading = COMMON_HEADING  # 文件开头没有标题时视作通用节
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s.startswith("##"):
            heading = s.lstrip("#").strip()
            sections.setdefault(heading, [])
            continue
        if not s or s.startswith("#"):
            continue
        m = re.match(r"^(.*?)\s*=>\s*(.*)$", s)
        if m:
            wrong, right = m.group(1).strip(), m.group(2).strip()
            if wrong and right:
                sections.setdefault(heading, []).append((wrong, right))

    if domain:
        picked = [h for h in sections if COMMON_HEADING in h or domain in h]
        if not picked:
            print(f"[glossary] 没有匹配「{domain}」的节，可用：{'、'.join(sections)}",
                  file=sys.stderr)
    else:
        picked = list(sections)

    pairs = [p for h in picked for p in sections[h]]
    pairs.sort(key=lambda p: len(p[0]), reverse=True)
    return pairs


def apply_glossary(text: str, pairs: list[tuple[str, str]]) -> str:
    """英文按词边界替换，中文直接替换。"""
    for wrong, right in pairs:
        if re.fullmatch(r"[A-Za-z0-9 ._+-]+", wrong):
            text = re.sub(rf"(?<![A-Za-z0-9]){re.escape(wrong)}(?![A-Za-z0-9])",
                          right, text, flags=re.I)
        else:
            text = text.replace(wrong, right)
    return text
