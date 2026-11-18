# AGENTS.md — 给未来的自己（和别的 agent）

## 硬规则

1. **每次改动都提交并推送。** 改完 `SKILL.md`、脚本、术语表或文档，立刻：
   ```bash
   git add -A
   git commit -m "<type>: <一句话>"
   git push
   ```
   不要把改动攒在本地。远端是 `https://github.com/KDByyh/video-notes.git`。

2. **不要提交任何音视频、模型或运行产物。** `.gitignore` 已覆盖 `frames/`、`sheets/`、`*.mp4`、`*.m4a`、`transcript*.txt/md/srt`。产物只留在工作区的 `视频总结/` 里。

3. **改脚本后自检。** bash 脚本先 `bash -n`，Python 先 `python -m py_compile`，再跑一遍 90 秒小样本（见下）。

## 本地回归测试

```bash
# 90 秒样本，验证 GPU/CPU 两条路径都能出稿
ffmpeg -hide_banner -loglevel error -y -i sample.m4a -t 90 t90.m4a
python scripts/transcribe.py t90.m4a --out t90 --lang zh
head -3 t90/transcript_col.md

# 抽帧脚本
bash scripts/fetch-hd.sh "https://www.bilibili.com/video/BV1z7YJ6MERc/" ./t15 auto 1920 interval
```

判据：日志里出现 `[asr] 完成 N 句 … (X× 实时)  model=… dev=…`，`transcript_col.md` 行数远小于 `transcript.txt`，`frames/` 里帧宽 1920。

## 提交信息风格

`feat: 自动间隔抽帧` / `fix: cublas 缺失时跳过 CUDA` / `docs: 补 GPU 安装步骤` / `chore: 更新术语表`

## 别做的事

- 不要把 640 宽帧当默认（认不出 UI 小字）。
- 不要用 `scene` 跑长视频（会按时间顺序截断）。
- 不要把术语表的替换结果当事实，画面优先。
