#!/usr/bin/env python3
"""transcribe.py —— GPU 自适应的语音转写器，输出与 video_material 一致的格式。

用法:
  python transcribe.py AUDIO --out DIR [--model medium] [--lang zh]
                             [--glossary PATH] [--window 25] [--device auto|cuda|cpu]

产出:
  DIR/transcript.txt      [起-止] 文本（逐句，与原插件一致）
  DIR/transcript_col.md   按窗口合并后的可读稿（给模型读的那份）
  DIR/transcript.srt      字幕

设计要点:
  * device=auto 时依次尝试 cuda/float16 → cuda/int8_float16 → cpu/int8，任何一步失败自动降级；
  * 默认走 hf 镜像，避免国内直连 huggingface 卡住（可用 HF_ENDPOINT 覆盖）；
  * 转写完成后自动套用术语表（ASR 必错的人名/产品名），再生成合并稿。
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import time
from pathlib import Path

# --- 术语表 --------------------------------------------------------------

DEFAULT_GLOSSARY = Path(__file__).resolve().parent.parent / "references" / "glossary.md"


def load_glossary(path: Path | None) -> list[tuple[str, str]]:
    """解析 `错 => 对` 形式的术语表，跳过注释与空行，长词优先。"""
    if not path or not path.exists():
        return []
    pairs: list[tuple[str, str]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r"^(.*?)\s*=>\s*(.*)$", line)
        if m:
            wrong, right = m.group(1).strip(), m.group(2).strip()
            if wrong and right:
                pairs.append((wrong, right))
    pairs.sort(key=lambda p: len(p[0]), reverse=True)
    return pairs


def apply_glossary(text: str, pairs: list[tuple[str, str]]) -> str:
    for wrong, right in pairs:
        # 英文词按词边界替换，中文直接替换
        if re.fullmatch(r"[A-Za-z0-9 ._+-]+", wrong):
            text = re.sub(rf"(?<![A-Za-z0-9]){re.escape(wrong)}(?![A-Za-z0-9])", right, text, flags=re.I)
        else:
            text = text.replace(wrong, right)
    return text


# --- 转写 ----------------------------------------------------------------

def pick_models(model: str, device: str):
    if device == "cuda":
        return [(model, "cuda", "float16"), (model, "cuda", "int8_float16"), (model, "cpu", "int8")]
    if device == "cpu":
        return [(model, "cpu", "int8")]
    return [(model, "cuda", "float16"), (model, "cuda", "int8_float16"),
            (model, "cpu", "int8"), (model, "cpu", "float32")]


def fmt(t: float) -> str:
    return f"{t:.1f}"


def run(audio: Path, out: Path, model: str, lang: str, device: str,
        glossary: list[tuple[str, str]], window: int, beam: int) -> int:
    from faster_whisper import WhisperModel  # 延迟导入，--help 不需要它

    out.mkdir(parents=True, exist_ok=True)
    last_err = None
    for name, dev, ct in pick_models(model, device):
        try:
            t0 = time.time()
            print(f"[asr] 尝试 {name} / {dev} / {ct}", file=sys.stderr)
            m = WhisperModel(name, device=dev, compute_type=ct)
            segs, info = m.transcribe(
                str(audio), language=None if lang in ("", "auto") else lang,
                beam_size=beam, vad_filter=True,
                vad_parameters={"min_silence_duration_ms": 400},
                condition_on_previous_text=False,
            )
            rows = []
            for s in segs:  # 生成器，边转边写
                text = apply_glossary(s.text.strip(), glossary)
                if not text:
                    continue
                rows.append((s.start, s.end, text))
                if len(rows) % 50 == 0:
                    print(f"[asr] {rows[-1][1]:.0f}s …", file=sys.stderr)
            if not rows:
                raise RuntimeError("零结果")
            dur = rows[-1][1]
            print(f"[asr] 完成 {len(rows)} 句 / 覆盖 {dur:.0f}s / 用时 {time.time() - t0:.0f}s "
                  f"({dur / max(time.time() - t0, 1e-9):.1f}× 实时)  dev={dev}", file=sys.stderr)
            write_outputs(rows, out, window)
            return 0
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            print(f"[asr] {dev}/{ct} 失败：{type(exc).__name__}: {str(exc)[:200]}", file=sys.stderr)
    print(f"[asr] 全部尝试失败：{last_err}", file=sys.stderr)
    return 1


def write_outputs(rows, out: Path, window: int) -> None:
    txt = out / "transcript.txt"
    with txt.open("w", encoding="utf-8") as f:
        f.write(f"# 转写：{len(rows)} 句，由 transcribe.py 生成\n")
        for a, b, t in rows:
            f.write(f"[{a:.1f}-{b:.1f}] {t}\n")

    srt = out / "transcript.srt"
    with srt.open("w", encoding="utf-8") as f:
        for i, (a, b, t) in enumerate(rows, 1):
            f.write(f"{i}\n{ts(a)} --> {ts(b)}\n{t}\n\n")

    md = out / "transcript_col.md"
    with md.open("w", encoding="utf-8") as f:
        f.write(f"# 合并稿（每 {window}s 一行）\n\n")
        buf, start = [], rows[0][0]
        for a, b, t in rows:
            if a - start >= window and buf:
                f.write(f"[{clock(start)}] " + "".join(buf) + "\n")
                buf, start = [], a
            buf.append(t if t.endswith(("。", "！", "？", "，", "、", "；")) else t + "，")
        if buf:
            f.write(f"[{clock(start)}] " + "".join(buf) + "\n")
    print(f"[out] {txt}\n[out] {md}\n[out] {srt}", file=sys.stderr)


def ts(sec: float) -> str:
    h, rem = divmod(int(sec), 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d},000"


def clock(sec: float) -> str:
    m, s = divmod(int(sec), 60)
    return f"{m:02d}:{s:02d}"


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("audio", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--model", default="medium")
    p.add_argument("--lang", default="zh")
    p.add_argument("--device", default="auto", choices=["auto", "cuda", "cpu"])
    p.add_argument("--glossary", type=Path, default=DEFAULT_GLOSSARY)
    p.add_argument("--window", type=int, default=25, help="合并稿每行覆盖的秒数")
    p.add_argument("--beam", type=int, default=5)
    a = p.parse_args()

    if not os.environ.get("HF_ENDPOINT"):
        os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

    return run(a.audio, a.out, a.model, a.lang, a.device,
               load_glossary(a.glossary), a.window, a.beam)


if __name__ == "__main__":
    raise SystemExit(main())
