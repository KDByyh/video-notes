#!/usr/bin/env python3
"""verify-code.py —— 校验 Markdown 里抄出来的代码块/公式块，能不能"真的成立"。

为什么需要：从截图誊写代码时，最危险的不是明显错误，而是"看起来对"的错误
（i/1/l、下划线与空格、上标下标看反、少一个右括号）。人眼复核很贵，编译器免费。

用法:
  python verify-code.py NOTES.md                # 校验所有带语言标记的代码块
  python verify-code.py NOTES.md --lang python  # 只校验某一种
  python verify-code.py NOTES.md --strict       # 无法校验的语言也算失败

支持: python / bash / sh / json / javascript / latex / yaml(未实现)
退出码: 0 = 全部通过或跳过；1 = 内容错误，2 = 严格模式缺工具，3 = 异常。
"""
from __future__ import annotations

import argparse
import metadata
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

FENCE = re.compile(r"^(`{3,}|~{3,})\s*([^\s`~]*)(?:\s+.*)?$")

ALIASES = {
    "py": "python", "python3": "python",
    "sh": "bash", "shell": "bash", "zsh": "bash", "console": "bash",
    "js": "javascript", "node": "javascript", "mjs": "javascript",

    "tex": "latex", "math": "latex",
    "yml": "yaml",
}


def blocks(text: str):
    """返回 [(lang, start_line, code)]，start_line 是代码首行的行号（1 起）。"""
    out, lang, buf, start = [], None, [], 0
    for i, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if lang is None:
            m = FENCE.match(stripped)
            if m:
                marker, lang = m.group(1), m.group(2).lower()
                buf, start = [], i + 1
            elif stripped == "$$":
                marker, lang, buf, start = "$$", "latex", [], i + 1
            elif stripped.startswith("$$") and stripped.endswith("$$"):
                out.append(("latex", i, stripped[2:-2]))
        elif stripped == marker or (marker != "$$" and len(stripped) >= len(marker)
                                    and not stripped.strip(marker[0])):
            out.append((lang, start, "\n".join(buf)))
            lang = None
        else:
            buf.append(line)
    if lang is not None:
        raise ValueError(f"{start-1} {lang} FAIL 未闭合代码或公式块")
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
    finally:
        Path(tmp).unlink(missing_ok=True)


def check_python(src: str):
    import ast
    try:
        ast.parse(src)
        return True, ""
    except SyntaxError as e:
        return False, f"SyntaxError 第 {e.lineno} 行：{e.msg}"


def check_bash(src: str):
    ok, msg = run(["bash", "-n"], src, ".sh")
    return (ok, msg.splitlines()[0] if msg else "") if ok is not None else (None, msg)


def check_json(src: str):
    try:
        json.loads(src)
        return True, ""
    except json.JSONDecodeError as e:
        return False, f"SyntaxError 第 {e.lineno} 行：{e.msg}"


def check_js(src: str):
    ok, msg = run(["node", "--check"], src, ".mjs")
    if ok is None:
        return None, "没装 node"
    return ok, (msg.splitlines()[0] if msg else "")


def check_latex(src: str):
    """没有 TeX 环境也能查三件事：括号配对、begin/end 配对、$ 配对。"""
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

    stack = []
    for op, env in re.findall(r"\\(begin|end)\{([^}]+)\}", src):
        if op == "begin":
            stack.append(env)
        elif not stack or stack.pop() != env:
            bad.append(f"环境不配对 {env}")
    if stack:
        bad.append(f"未关闭环境 {stack}")

    for line_no, line in enumerate(src.splitlines(), 1):
        if len(re.findall(r"(?<!\\)\$", line)) % 2:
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
    try:
        _, body = metadata.split(text)
        items = blocks("\n" * (text.count("\n") - body.count("\n")) + body)
    except ValueError as err:
        print(err)
        return 1
    if not items:
        print("N/A 没有找到代码块")
        return 0

    status = 0
    count = 0
    for lang, line, code in items:
        key = ALIASES.get(lang, lang)
        if a.lang and key != ALIASES.get(a.lang.lower(), a.lang.lower()):
            continue
        if not code.strip() or key in ("text", "plaintext"):
            continue
        count += 1
        fn, _ = CHECKERS.get(key, (None, ""))
        try:
            ok, msg = fn(code) if fn else (None, "无校验器，未检查")
            if ok is None:
                result, rc = "MISSING", 2 if a.strict else 0
            elif ok:
                result, rc = "PASS", 0
                if key == "latex":
                    msg = "仅花括号、环境和行内 $ 配对"
            else:
                result, rc = "FAIL", 1
        except Exception as err:
            result, rc, msg = "ERROR", 3, str(err)
        status = max(status, rc)
        if rc or not a.quiet:
            print(f"{line:>6}  {key or '(未标注)':<12} {result:<8} {msg}")
    if not count:
        print("N/A 无适用代码块")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
