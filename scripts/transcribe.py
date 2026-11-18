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
        start: float = 0.0, end: float = 0.0, cuda_ok: bool = True) -> int:
    from faster_whisper import WhisperModel  # 延迟导入，--help 不需要它

    out.mkdir(parents=True, exist_ok=True)
    last_err = None
    for name, dev, ct in pick_attempts(resolve_model(model, device), device, cuda_ok):
        try:
            t0 = time.time()
            print(f"[asr] 尝试 {name} / {dev} / {ct}", file=sys.stderr)
            m = WhisperModel(name, device=dev, compute_type=ct)
            kwargs = dict(
                language=None if lang in ("", "auto") else lang,
                beam_size=beam, vad_filter=True,
                vad_parameters={"min_silence_duration_ms": 400},
                condition_on_previous_text=False,
            )
            if end > start:
                kwargs["clip_timestamps"] = [float(start), float(end)]
            segs, info = m.transcribe(str(audio), **kwargs)
            total = (end - start) if end > start else (getattr(info, "duration", 0) or 0)
            rows = []
            for s in segs:  # 生成器，边转边写
                text = apply_glossary(s.text.strip(), glossary)
                if not text:
                    continue
                rows.append((s.start, s.end, text))
                if len(rows) % 40 == 0:
                    pct = f" {s.end / total * 100:.0f}%" if total else ""
                    print(f"[asr] {s.end:.0f}s{pct} …", file=sys.stderr)
            if not rows:
                raise RuntimeError("零结果")
            dt = max(time.time() - t0, 1e-9)
            dur = rows[-1][1] - rows[0][0]
            print(f"[asr] 完成 {len(rows)} 句 / 覆盖 {dur:.0f}s / 用时 {dt:.0f}s "
                  f"({dur / dt:.1f}× 实时)  model={name} dev={dev}", file=sys.stderr)
            write_outputs(rows, out, window)
            return 0
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            print(f"[asr] {name}/{dev}/{ct} 失败：{type(exc).__name__}: {str(exc)[:200]}",
                  file=sys.stderr)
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
    p.add_argument("--beam", type=int, default=5)
    p.add_argument("--start", type=float, default=0.0, help="只转该秒之后的片段")
    p.add_argument("--end", type=float, default=0.0, help="只转到该秒（0 表示到结尾）")
    a = p.parse_args()

    if not os.environ.get("HF_ENDPOINT"):
        os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

    dlls = setup_cuda_dlls()
    cuda_ok = cublas_present(dlls)
    if dlls:
        print(f"[asr] CUDA 运行库 {len(dlls)} 个目录已挂载（cublas={'OK' if cuda_ok else '缺失'}）",
              file=sys.stderr)
    elif device != "cpu":
        print("[asr] 未找到 pip 版 CUDA 运行库，走 CPU。"
              "需要 GPU 可执行：pip install nvidia-cublas-cu12 nvidia-cudnn-cu12",
              file=sys.stderr)

    return run(a.audio, a.out, a.model, a.lang, a.device,
               load_glossary(a.glossary), a.window, a.beam, a.start, a.end, cuda_ok)


if __name__ == "__main__":
    raise SystemExit(main())
