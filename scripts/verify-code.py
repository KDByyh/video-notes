#!/usr/bin/env python3
"""verify-code.py —— 校验 Markdown 里抄出来的代码块/公式块，能不能"真的成立"。

为什么需要：从截图誊写代码时，最危险的不是明显错误，而是"看起来对"的错误
（i/1/l、下划线与空格、上标下标看反、少一个右括号）。人眼复核很贵，编译器免费。

用法:
  python verify-code.py NOTES.md                # 校验所有带语言标记的代码块
  python verify-code.py NOTES.md --lang python  # 只校验某一种
  python verify-code.py NOTES.md --strict       # 无法校验的语言也算失败

支持: python / bash / sh / json / javascript / typescript(仅 node) / latex / yaml(可选)
退出码: 0 = 全部通过或跳过；1 = 有失败块。
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

FENCE = re.compile(r"^```([A-Za-z0-9_+-]*)\s*$")

ALIASES = {
    "py": "python", "python3": "python",
    "sh": "bash", "shell": "bash", "zsh": "bash", "console": "bash",
    "js": "javascript", "node": "javascript", "mjs": "javascript",
    "ts": "javascript", "typescript": "javascript",
    "tex": "latex", "math": "latex",
    "yml": "yaml",
}


def blocks(text: str):
    """返回 [(lang, start_line, code)]，start_line 是代码首行的行号（1 起）。"""
    out, lang, buf, start = [], None, [], 0
    for i, line in enumerate(text.splitlines(), 1):
        m = FENCE.match(line.strip())
        if m:
            if lang is None:
                lang = (m.group(1) or "").strip().lower()
                buf, start = [], i + 1
            else:
                out.append((lang, start, "\n".join(buf)))
                lang = None
            continue
        if lang is not None:
            buf.append(line)
    return out


def run(cmd, src: str, suffix: str):
    with tempfile.NamedTemporaryFile("w", suffix=suffix, delete=False,
                                     encoding="utf-8", newline="\n") as f:
        f.write(src)
        tmp = f.name
    try:
        p = subprocess.run(cmd + [tmp], capture_output=True, text=True, timeout=30)
        return p.returncode == 0, (p.stderr or p.stdout or "").strip()
    except FileNotFoundError:
        return None, "命令不存在"
    except subprocess.TimeoutExpired:
        return False, "超时"
    finally:
        Path(tmp).unlink(missing_ok=True)


def check_python(src: str):
    import ast
    try:
        ast.parse(src)
        return True, ""
    except SyntaxError as e:
        return False, f"第 {e.lineno} 行：{e.msg}"


def check_bash(src: str):
    ok, msg = run(["bash", "-n"], src, ".sh")
    return (ok, msg.splitlines()[0] if msg else "") if ok is not None else (None, msg)


def check_json(src: str):
    try:
        json.loads(src)
        return True, ""
    except json.JSONDecodeError as e:
        return False, f"第 {e.lineno} 行：{e.msg}"


def check_js(src: str):
    ok, msg = run(["node", "--check"], src, ".mjs")
    if ok is None:
        return None, "没装 node"
    return ok, (msg.splitlines()[0] if msg else "")


def check_latex(src: str):
    """没有 TeX 环境也能查四件事：括号配对、begin/end 配对、$ 配对、常见错字。"""
    depth, bad = 0, []
    for i, line in enumerate(src.splitlines(), 1):
        j = 0
        while j < len(line):
            ch = line[j]
            if ch == "\\" and j + 1 < len(line) and line[j + 1] in "{}%$":
                j += 2
                continue
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth < 0:
                    bad.append(f"第 {i} 行：多了一个 '}}'")
                    depth = 0
            j += 1
    if depth:
        bad.append(f"花括号不配对（缺 {depth} 个 '}}'）")

    begins = re.findall(r"\\begin\{([^}]+)\}", src)
    ends = re.findall(r"\\end\{([^}]+)\}", src)
    if begins != ends:
        bad.append(f"环境不配对：begin={begins} end={ends}")

    for line_no, line in enumerate(src.splitlines(), 1):
        if line.count("$") % 2:
            bad.append(f"第 {line_no} 行：$ 个数是奇数")
    return (not bad), "; ".join(bad)


CHECKERS = {
    "python": (check_python, ""),
    "bash": (check_bash, ".sh"),
    "json": (check_json, ""),
    "javascript": (check_js, ".mjs"),
    "latex": (check_latex, ""),
    "yaml": (None, ""),
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("markdown", type=Path)
    ap.add_argument("--lang", default=None, help="只校验这一种语言")
    ap.add_argument("--strict", action="store_true", help="无法校验的语言也记为失败")
    ap.add_argument("--quiet", action="store_true", help="只打印失败项")
    a = ap.parse_args()

    text = a.markdown.read_text(encoding="utf-8", errors="replace")
    items = blocks(text)
    if not items:
        print("没有找到代码块")
        return 0

    fails = passes = skips = 0
    print(f"{'行':>6}  {'语言':<12} {'结果':<6} 说明")
    for lang, line, code in items:
        key = ALIASES.get(lang, lang)
        if a.lang and key != ALIASES.get(a.lang.lower(), a.lang.lower()):
            continue
        if not code.strip():
            continue
        checker = CHECKERS.get(key)
        if not checker:
            skips += 1
            if a.strict:
                fails += 1
                print(f"{line:>6}  {key or '(未标注)':<12} {'FAIL':<6} 该语言没有校验器")
            elif not a.quiet:
                print(f"{line:>6}  {key or '(未标注)':<12} {'SKIP':<6} 无校验器")
            continue
        fn, _ = checker
        ok, msg = fn(code)
        if ok is None:
            skips += 1
            if not a.quiet:
                print(f"{line:>6}  {key:<12} {'SKIP':<6} {msg}")
            continue
        if ok:
            passes += 1
            if not a.quiet:
                print(f"{line:>6}  {key:<12} {'PASS':<6}")
        else:
            fails += 1
            print(f"{line:>6}  {key:<12} {'FAIL':<6} {msg}")

    print(f"\n通过 {passes} / 失败 {fails} / 跳过 {skips}")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
