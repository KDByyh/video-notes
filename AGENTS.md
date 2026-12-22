# AGENTS.md — 给未来的自己（和别的 agent）

## 接手开发任务

先读 [当前进度](PROJECT-STATUS.md) 与 [长期决策](docs/design/DECISIONS.md)，按进度页指定的实施计划继续。每次交接更新首个未完成项、实测结果和证据位置。用户最新安排优先。独立盲测制作只读取分配给该组的输入，不阅读含参照答案的状态页、实验计划、评测报告或其他组稿件。

当前开发按 [v4.0 主计划](docs/design/V4-PLAN.md) 和进度页的首个未完成工作包执行。旧实验文档仅供追溯，勿自动续跑 B6.3。每批同步当前状态、验收证据与 CHANGELOG。适用的回归见下文。

## 硬规则

1. **每次改动都提交并推送。** 改完 `SKILL.md`、脚本、术语表或文档，立刻：
   ```bash
   git add -- PROJECT-STATUS.md CHANGELOG.md  # 示例，按本批实际修改列出文件
   git diff --cached --check
   git commit -m "<type>: <一句话>"
   git push  # 在获得推送授权且环境允许时执行
   ```
   先检查暂存差异。若推送被拒，保留本地提交并记录原因与待推范围。远端是 `https://github.com/KDByyh/video-notes.git`。

2. **不要提交任何音视频、模型或运行产物。** `.gitignore` 已覆盖 `frames/`、`sheets/`、`*.mp4`、`*.m4a`、`transcript*.txt/md/srt`。产物只留在工作区的 `视频总结/` 里。
   **队列数据也不进仓**：`queue.jsonl` / `hook.log` / `token.txt` 只放全局目录 `%USERPROFILE%\.dsh\video-notes-hook\`，仓里只留 `webhook/` 的代码。

3. **改脚本后自检。** bash 脚本先 `bash -n`，Python 先 `python -m py_compile`，再跑一遍 90 秒小样本（见下）。

## 本地回归测试

从仓库根目录执行。以下 Bash 命令使用可用的 Python 3，队列测试使用临时目录，避免访问真实队列。完整回归包含 [90 秒合成片与源时间核对](tests/test_timing.py)。

```bash
(
  set -eu
  for file in setup.sh scripts/*.sh; do bash -n "$file"; done
  python3 -m py_compile scripts/*.py webhook/*.py tests/*.py
  python3 -m unittest discover -s tests
  PYTHON="$(command -v python3)" bash scripts/selftest.sh
)
```

期望所有测试通过且输出 `SELFTEST PASS`。有跳过项应列明原因。若涉及 ASR 或远程下载，再按 [README](README.md) 在仓库外用获准的 90 秒语音与目标片源分项验证 CPU、CUDA、真实标题和源尺寸。先用 `python3 scripts/downloader.py` 验证实际下载器。缺设备、素材或依赖时记未测，合成片不代替在线与转写验证。

## 提交信息风格

`feat: 自动间隔抽帧` / `fix: cublas 缺失时跳过 CUDA` / `docs: 补 GPU 安装步骤` / `chore: 更新术语表`

**每次提交同步更新 `CHANGELOG.md`**（写清改了什么、怎么验收），否则下次接手的人只能读 diff。

## 别做的事

- 不要把 640 宽帧当默认（认不出 UI 小字）。
- 不要用 `scene` 跑长视频（会按时间顺序截断）。
- 不要把术语表的替换结果当事实，画面优先。
