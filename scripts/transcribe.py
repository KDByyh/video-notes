#!/usr/bin/env python3
"""transcribe.py —— GPU 自适应的语音转写器，输出与 video_material 一致的格式。

用法:
  python transcribe.py AUDIO --out DIR [--model auto] [--lang zh]
                             [--glossary PATH] [--window 25] [--device auto|cuda|cpu]
                             [--start 0] [--end 0]

产出:
  DIR/transcript.txt      [起-止] 文本（逐句，与原插件一致）
  DIR/transcript_col.md   按窗口合并后的可读稿（给模型读的那份）
  DIR/transcript.srt      字幕

设计要点:
  * device=auto 时依次尝试 cuda/float16 → cuda/int8_float16 → cpu/int8 → cpu/float32，任何一步失败自动降级；
  * model=auto 时优先用本地已缓存的模型（medium > small > base > tiny），
    缓存缺位才按 medium → small → base 顺序下载，避免直连 huggingface 卡死；
  * 默认走 hf 镜像（可用 HF_ENDPOINT 覆盖）；
  * 转写完成后自动套用术语表（ASR 必错的人名/产品名），再生成合并稿；
  * --start/--end 只转指定区间，deep 档核对关键片段时用。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

# --- 术语表 --------------------------------------------------------------

DEFAULT_GLOSSARY = Path(__file__).resolve().parent.parent / "references" / "glossary.md"

# 术语表读写抽到 glossary.py，merge-transcript.py 共用同一份实现
sys.path.insert(0, str(Path(__file__).resolve().parent))
from task import safe
from glossary import apply_glossary, load_glossary  # noqa: E402
# Keep the CLI queue.py from shadowing stdlib queue in model downloads.
sys.path[:] = [p for p in sys.path if Path(p).resolve() != Path(__file__).resolve().parent]


# --- CUDA DLL 引导 -------------------------------------------------------

def setup_cuda_dlls() -> list[str]:
    """把 pip 版 CUDA 运行库（nvidia-*-cu12）加进 DLL 搜索路径。

    Windows 上 CTranslate2 只认 PATH/known dirs，pip 装的 cublas/cudnn 在
    site-packages/nvidia/*/bin 下，不加这一步会报
    “Library cublas64_12.dll is not found or cannot be loaded”。
    """
    import site

    roots: list[str] = []
    try:
        roots.extend(site.getsitepackages())
    except AttributeError:  # pragma: no cover
        pass
    if site.getusersitepackages():
        roots.append(site.getusersitepackages())

    subs = (
        "nvidia/cublas/bin", "nvidia/cudnn/bin", "nvidia/cuda_runtime/bin",
        "nvidia/cuda_nvrtc/bin", "nvidia/cufft/bin", "nvidia/curand/bin",
        # 有些环境把 DLL 直接摊在包目录下
        "nvidia/cublas", "nvidia/cudnn",
    )
    added: list[str] = []
    for root in roots:
        for sub in subs:
            p = Path(root, *sub.split("/"))
            if not p.is_dir():
                continue
            try:
                os.add_dll_directory(str(p))
            except (AttributeError, OSError):
                pass
            os.environ["PATH"] = str(p) + os.pathsep + os.environ.get("PATH", "")
            added.append(str(p))
    return added


def cublas_present(dll_dirs: list[str]) -> bool:
    """确认 cublas64_12.dll 真的能被找到，避免明知必败还去试 CUDA。"""
    if os.name != "nt":
        return True  # Linux/macOS 交给 ld 自己找，报错也快
    for d in dll_dirs:
        try:
            if any(Path(d, n).is_file() for n in ("cublas64_12.dll", "cublasLt64_12.dll")):
                return True
        except OSError:
            continue
    # pip 没装，但系统 CUDA 可能已就位
    for p in os.environ.get("PATH", "").split(os.pathsep):
        try:
            if p and Path(p, "cublas64_12.dll").is_file():
                return True
        except OSError:
            continue
    return False


# --- 模型与设备选择 ------------------------------------------------------

#: 质量从高到低；auto 模式按此顺序找本地缓存
MODEL_ORDER = ["large-v3", "medium", "small", "base", "tiny"]
#: 太大的模型在 8G 显存上不值得，auto 只考虑这几个
AUTO_CANDIDATES = ["medium", "small", "base", "tiny"]


def hf_cache_dir() -> Path:
    env = os.environ.get("HUGGINGFACE_HUB_CACHE") or os.environ.get("HF_HUB_CACHE")
    if env:
        return Path(env)
    home = os.environ.get("HF_HOME")
    if home:
        return Path(home) / "hub"
    return Path.home() / ".cache" / "huggingface" / "hub"


def cached_models() -> set[str]:
    """扫描 HF 缓存，返回已完整下载（含 model.bin）的 faster-whisper 模型名。"""
    names: set[str] = set()
    root = hf_cache_dir()
    if not root.is_dir():
        return names
    try:
        for d in root.iterdir():
            if not d.is_dir() or "faster-whisper-" not in d.name:
                continue
            # 只看 snapshots 里是否真有 model.bin：下载到一半的目录同样有大小，
            # 但缺 model.bin，离线时会抛 IncompleteSnapshotError，白跑一轮。
            snaps = d / "snapshots"
            if not snaps.is_dir():
                continue
            if any((s / "model.bin").is_file() for s in snaps.iterdir() if s.is_dir()):
                names.add(d.name.split("faster-whisper-", 1)[1])
    except OSError:
        pass
    return names


def resolve_model(model: str, device: str) -> list[str]:
    """把 --model 展开成按优先级排列的模型名列表。"""
    if model != "auto":
        return [model]
    have = cached_models()
    picks = [m for m in AUTO_CANDIDATES if m in have]
    if picks:
        return picks
    # 一个都没缓存：GPU 用 medium，CPU 用 small，失败再降级
    return ["medium", "small", "base"] if device != "cpu" else ["small", "base", "tiny"]


def pick_attempts(models: list[str], device: str,
                  cuda_ok: bool = True) -> list[tuple[str, str, str]]:
    """生成 (model, device, compute_type) 尝试序列。"""
    devs = {
        "cuda": [("cuda", "float16"), ("cuda", "int8_float16"), ("cpu", "int8")],
        "cpu": [("cpu", "int8"), ("cpu", "float32")],
        "auto": [("cuda", "float16"), ("cuda", "int8_float16"),
                 ("cpu", "int8"), ("cpu", "float32")],
    }[device]
    if not cuda_ok:
        # 缺 cublas 时 cuda 分支必然失败，int8_float16 还可能静默挂死，直接跳过
        devs = [(d, c) for d, c in devs if d != "cuda"] or [("cpu", "int8")]
    attempts: list[tuple[str, str, str]] = []
    for m in models:
        for dev, ct in devs:
            attempts.append((m, dev, ct))
    return attempts


# --- 转写 ----------------------------------------------------------------

def run(audio: Path, out: Path, model: str, lang: str, device: str,
        glossary: list[tuple[str, str]], window: int, beam: int,
        start: float = 0.0, end: float = 0.0, cuda_ok: bool = True,
        initial_prompt: str = "", vad=True, diagnostics=False, single_attempt=False) -> int:
    out = safe(out)
    for name in ("transcript.txt", "transcript.srt", "transcript_col.md"):
        if safe(out/name).exists():
            print(f"[asr] 输出已存在 {out/name}，请使用新目录", file=sys.stderr)
            return 1
    try:
        from faster_whisper import WhisperModel
    except ImportError as err:
        print(f"[asr] 缺少转写依赖 faster-whisper {err}", file=sys.stderr)
        return 1

    out.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    failures = []
    if not cuda_ok and device != "cpu":
        failures.append("CUDA 未通过运行库检测")
    last_err = None
    attempts = pick_attempts(resolve_model(model, device), device, cuda_ok)
    for name, dev, ct in (attempts[:1] if single_attempt else attempts):
        try:
            t0 = time.time()
            print(f"[asr] 尝试 {name} / {dev} / {ct}", file=sys.stderr)
            m = WhisperModel(name, device=dev, compute_type=ct)
            kwargs = dict(
                language=None if lang in ("", "auto") else lang,
                beam_size=beam, vad_filter=vad,
                vad_parameters={"min_silence_duration_ms": 400},
                condition_on_previous_text=False,
            )
            if initial_prompt.strip():
                # 空串会被 faster-whisper 当成有效提示，必须判空后再传
                kwargs["initial_prompt"] = initial_prompt.strip()
            if end > start:
                kwargs["clip_timestamps"] = [float(start), float(end)]
            segs, info = m.transcribe(str(audio), **kwargs)
            total = (end - start) if end > start else (getattr(info, "duration", 0) or 0)
            limit = getattr(info, "duration", 0) or float("inf")
            if end > start:
                limit = min(limit, end)
            segments = []
            rows = []
            for s in segs:  # 生成器，边转边写
                text = apply_glossary(s.text.strip(), glossary)
                stop = min(s.end, limit)
                if stop <= s.start or not any(ch.isalnum() for ch in text):
                    continue
                segments.append(dict(start=s.start, end=stop, raw=s.text.strip(), text=text))
                rows.append((s.start, stop, text))
                if len(rows) % 40 == 0:
                    pct = f" {s.end / total * 100:.0f}%" if total else ""
                    print(f"[asr] {s.end:.0f}s{pct} …", file=sys.stderr)
            if diagnostics:
                report = dict(model=name, device=dev, precision=ct, fallback=failures,
                              duration=getattr(info, "duration", None), lang=lang, beam=beam,
                              vad=vad, prompt=initial_prompt, segments=segments,
                              elapsed=round(time.monotonic()-started, 3))
                with safe(out/"transcript.diagnostics.json").open("x",encoding="utf8") as f:
                    json.dump(report, f, ensure_ascii=False, indent=2)
            if not rows and diagnostics:
                print("[asr] 零结果，已记录诊断", file=sys.stderr)
                return 1
            if not rows:
                raise RuntimeError("零结果")
            write_outputs(rows, out, window)
            dt = max(time.time() - t0, 1e-9)
            dur = rows[-1][1] - rows[0][0]
            print(f"[asr] 完成 {len(rows)} 句 / 首尾跨度 {dur:.0f}s / 用时 {dt:.0f}s "
                  f"({dur / dt:.1f}× 实时)  model={name} dev={dev}", file=sys.stderr)
            return 0
        except Exception as exc:  # noqa: BLE001
            failures.append(f"{name}/{dev}/{ct} {type(exc).__name__}: {str(exc)[:160]}")
            last_err = exc
            print(f"[asr] {name}/{dev}/{ct} 失败：{type(exc).__name__}: {str(exc)[:200]}",
                  file=sys.stderr)
    print(f"[asr] 全部尝试失败：{last_err}", file=sys.stderr)
    return 1


def write_outputs(rows, out: Path, window: int) -> None:
    txt = out / "transcript.txt"
    with txt.open("x", encoding="utf-8") as f:
        f.write(f"# 转写：{len(rows)} 句，由 transcribe.py 生成\n")
        for a, b, t in rows:
            f.write(f"[{a:.1f}-{b:.1f}] {t}\n")

    srt = out / "transcript.srt"
    with srt.open("x", encoding="utf-8") as f:
        for i, (a, b, t) in enumerate(rows, 1):
            f.write(f"{i}\n{ts(a)} --> {ts(b)}\n{t}\n\n")

    md = out / "transcript_col.md"
    with md.open("x", encoding="utf-8") as f:
        f.write(f"# 合并稿（每 {window}s 一行，共 {len(rows)} 句压缩自 transcript.txt）\n\n")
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
    p.add_argument("--model", default="auto",
                   help="auto（默认，优先用本地缓存）或 tiny/base/small/medium/large-v3")
    p.add_argument("--lang", default="zh", help="语言代码；auto 表示自动识别")
    p.add_argument("--device", default="auto", choices=["auto", "cuda", "cpu"])
    p.add_argument("--glossary", type=Path, default=DEFAULT_GLOSSARY)
    p.add_argument("--window", type=int, default=25, help="合并稿每行覆盖的秒数")
    p.add_argument("--single-attempt", action="store_true", help="仅运行一次，供局部复核使用")
    p.add_argument("--diagnostics", action="store_true", help="本地保存原始逐句结果与运行参数")
    p.add_argument("--no-vad", action="store_true")
    p.add_argument("--beam", type=int, default=5)
    p.add_argument("--start", type=float, default=0.0, help="只转该秒之后的片段")
    p.add_argument("--end", type=float, default=0.0, help="只转到该秒（0 表示到结尾）")
    p.add_argument("--initial-prompt", default="",
                   help="学科术语前导，显著减少谐音错字；约定一行、只放专名、≤60 字")
    p.add_argument("--domain", default=None,
                   help="只套用术语表里匹配这个关键字的节（如 数学 / Git / AI），"
                        "「通用」节总是套用；省略则全量套用")
    a = p.parse_args()

    if not a.audio.is_file():
        print(f"[asr] 音频不存在：{a.audio}", file=sys.stderr)
        return 2

    if not os.environ.get("HF_ENDPOINT"):
        os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

    prompt = a.initial_prompt.strip()
    if len(prompt) > 60:
        print(f"[asr] ⚠ initial_prompt {len(prompt)} 字，超过 60 字会开始带偏断句", file=sys.stderr)

    dlls = setup_cuda_dlls()
    cuda_ok = cublas_present(dlls)
    if dlls:
        print(f"[asr] CUDA 运行库 {len(dlls)} 个目录已挂载（cublas={'OK' if cuda_ok else '缺失'}）",
              file=sys.stderr)
    elif a.device != "cpu":
        print("[asr] 未找到 pip 版 CUDA 运行库，走 CPU。"
              "需要 GPU 可执行：pip install nvidia-cublas-cu12 nvidia-cudnn-cu12",
              file=sys.stderr)

    glossary = load_glossary(a.glossary, a.domain)
    print(f"[asr] 术语 {len(glossary)} 条（domain={a.domain or '全部'}）"
          + (f"，前导提示 {len(prompt)} 字" if prompt else ""), file=sys.stderr)

    code = run(a.audio, a.out, a.model, a.lang, a.device,
               glossary, a.window, a.beam, a.start, a.end, cuda_ok, prompt, not a.no_vad, a.diagnostics, a.single_attempt)
    if code != 0:
        # 退出码 4：所有模型/设备组合都失败，属于「素材或环境不足」，需要人决策
        print("[asr] 转写失败：检查音频是否含人声、模型是否可用", file=sys.stderr)
        return 4
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
