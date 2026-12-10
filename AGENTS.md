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
   **队列数据也不进仓**：`queue.jsonl` / `hook.log` / `token.txt` 只放全局目录 `%USERPROFILE%\.dsh\video-notes-hook\`，仓里只留 `webhook/` 的代码。

3. **改脚本后自检。** bash 脚本先 `bash -n`，Python 先 `python -m py_compile`，再跑一遍 90 秒小样本（见下）。

## 本地回归测试

```bash
# 1) 语法
bash -n scripts/*.sh && python -m py_compile scripts/*.py

# 2) 校验器自证（5 条断言，30 秒；第 5 条验队列跨工作区）
bash scripts/selftest.sh              # 期望 SELFTEST PASS

# 2b) 队列在任何目录都指向同一份
cd /tmp && python <skill>/scripts/queue.py path   # 必须打印 ~/.dsh/video-notes-hook/queue.jsonl

# 3) 90 秒样本，验证 GPU/CPU 两条路径都能出稿
ffmpeg -hide_banner -loglevel error -y -i sample.m4a -t 90 t90.m4a
python scripts/transcribe.py t90.m4a --out t90 --lang zh
head -3 t90/transcript_col.md

# 4) 抽帧 + 真实时间戳
MAXF=20 bash scripts/fetch-hd.sh "https://www.bilibili.com/video/BV1z7YJ6MERc/" ./t15 auto 1920 interval
wc -l < t15/frame_times.txt          # 必须等于帧数，不能是 0
test -f t15/source.json && echo "source.json OK"
```

判据：日志出现 `[asr] 完成 N 句 … (X× 实时)  model=… dev=…`；`transcript_col.md` 行数远小于 `transcript.txt`；帧宽 1920；`frame_times.txt` 行数 = 帧数；`source.json` 里的 title 不是乱码。

## 提交信息风格

`feat: 自动间隔抽帧` / `fix: cublas 缺失时跳过 CUDA` / `docs: 补 GPU 安装步骤` / `chore: 更新术语表`

**每次提交同步更新 `CHANGELOG.md`**（写清改了什么、怎么验收），否则下次接手的人只能读 diff。

## 别做的事

- 不要把 640 宽帧当默认（认不出 UI 小字）。
- 不要用 `scene` 跑长视频（会按时间顺序截断）。
- 不要把术语表的替换结果当事实，画面优先。
