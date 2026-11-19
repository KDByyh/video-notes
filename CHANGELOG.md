# 变更记录

按优化方案 <`video-notes-优化方案.md`> 分批落地。每批独立提交、独立验收。

---

## v3.2 — 批次三：可维护性（2026-11-19）

对应方案 O6 / O7 / O9 / O10 / O11。

### O11 `scripts/selftest.sh`（新增）

30 秒自证，四条断言：

1. 合格样本 → `check-notes` PASS
2. 缺一张图 → FAIL 且退出码 1
3. 图注时间不在 `frames_index.txt` → WARN
4. 语法错的代码块 → `verify-code` FAIL

现场造图（ffmpeg testsrc 1920×1080）与索引，跑完自动清理。踩坑记录：Windows 上 python 往文件里写中文默认 GBK，grep 匹配不上，所以脚本开头 `export PYTHONIOENCODING=utf-8`。

### O7 读图预算机制化

`check-notes.py --budget-log`（批次一已实现）在本批补齐用法：每读完一次图往 `WORK/readlog.txt` 追加 `sheet 1` / `frame 12` / `crop 1`，收尾由自检器统计「拼图 / 单帧 / 裁切」三项并给超预算 WARN。SKILL.md 第 6 步写清这套动作。

### O6 `references/task-template.md`（新增）

长视频派子代理的任务卡：视频信息、类型与骨架、转写与帧索引路径、图注与命名硬规则、读图预算、完事必跑的命令、禁止清单。派发话术只有一句「先读 `WORK/task.md`，按它执行」。

**不做硬隔离**：没有子代理能力时原地照 SKILL.md 做，行为一致；类型判断这种需要全局上下文的步骤不外包。

### O9 `stable` 参数经验值

SKILL.md 的 math-code 段补了一张「症状 → 调法」表（候选过少 / 过多 / 只覆盖前段），数值全部来自本机实测：3B1B 27:49 动画课用 `SCENE_T=0.012 SETTLE=2 MAXF=140` → 候选 650、保留 130 帧、覆盖 0:00–26:55。

### O10 路由隔离

不删触发词（会伤到自己的匹配），改为在 SKILL.md 开头加一句显式边界：只做总结/要点/时间轴/视频转文字，不产出逐段全覆盖长笔记，共存时用 `video-note`。

### 涉及文件

新增：`scripts/selftest.sh`、`references/task-template.md`
修改：`SKILL.md`、`README.md`、`CHANGELOG.md`、`AGENTS.md`

### 验收

```bash
bash scripts/selftest.sh      # SELFTEST PASS（4/4）
```

---

## v3.1 — 批次二：准确率与边界（2026-11-19）

对应方案 O4 / O5 / O8。目标是**把干预提前到 ASR 之前**，并且**不再静默降质**。

### O4 `transcribe.py --initial-prompt`

- 新增 `--initial-prompt`，透传给 faster-whisper 的 `initial_prompt`
- 空串会被 faster-whisper 当成有效提示，故判空后才传；>60 字给 WARN（超长会带偏断句）
- 约定：一行、只放专名、≤60 字

### O8 术语表分领域包

- `references/glossary.md` 重组为 `## 通用（所有领域都套，含产品名）` / `## 数学建模` / `## Git 与命令行` / `## 视频与剪辑`
- 新增共用模块 `scripts/glossary.py`（`load_glossary(path, domain)` + `apply_glossary`），`transcribe.py` 与 `merge-transcript.py` 都改成 import 它，消除两处重复实现
- 规则：`--domain 数学` 取「通用」节 + 标题含「数学」的节；省略则全量套用（向后兼容）
- 实测：全量 61 条 / 数学域 27 / Git 域 42 / 视频域 16（含通用）；`--domain 数学` 不再误替换 `Gate => Git`

### O5 退出码语义化

- `fetch-hd.sh`：启动检查 `yt-dlp/ffmpeg/ffprobe/python` → 缺则 `exit 2`；源宽 <1280 → **删掉半成品并 `exit 3`**（除非 `ALLOW_LOWRES=1`）；读不到视频流或时长 <3s → `exit 4`
- `transcribe.py`：音频不存在 → `exit 2`；所有模型/设备组合失败 → `exit 4`
- `merge-transcript.py`：解析不出句子 → `exit 4`
- `SKILL.md` 失败分支表加「退出码」列，并写明**只有 3 允许停下来问用户**，其余自行降级并记 WARN

### 涉及文件

新增：`scripts/glossary.py`
修改：`scripts/transcribe.py`、`scripts/merge-transcript.py`、`scripts/fetch-hd.sh`、`references/glossary.md`、`SKILL.md`、`README.md`、`CHANGELOG.md`

### 验收

- `transcribe.py /nope.m4a` → 退出码 2；`merge-transcript.py 空文件` → 退出码 4
- 术语分节：`Gate Hub` 在 Git 域正确变成 `GitHub`（曾经因为分节把它挪走而退化成 `Git Hub`，已修）
- `--help` 里 `--initial-prompt` / `--domain` 均在

---

## v3.0 — 批次一：产物闭环（2026-11-19）

对应方案 O1 / O2 / O3。目标是**让产物自己证明自己**，且缺图能补。

### O1 成品自检器 `scripts/check-notes.py`（新增）

把「人工勾选 7 条」变成可执行断言。

- 校验：图片存在 + JPEG 宽度 ≥1280 + 数量 10~15 + 命名是否带时间戳 + 图注格式 `*mm:ss 内容（1080P）*` + 图注时间是否真落在 `frames_index.txt` 里 + 数字附近有无 `（画面/讲述 mm:ss）` + 素材目录残留音视频 + 有无 `source.json`
- 选项：`--work` `--min-img/--max-img` `--min-width` `--budget-log`（读图预算统计）`--json`
- 退出码：0 全过 / 1 有 FAIL / 2 用法错误
- 特意不做文风评价，只查规范里写死的东西

**验收**：三条已有笔记全部 PASS（旧笔记给「旧命名」「无 source.json」WARN）；删一张图 → FAIL 且退出码 1。

### O3 真实时间戳 + `source.json`（`fetch-hd.sh` 改造）

- `interval` 分支也走 `showinfo`，`frame_times.txt` 记录每帧真实 `pts_time`，不再用 `(i-1)*EVERY` 反推
- `frames_index.txt` 增第三列：精确秒数（如 `162.0`），图注需要更细的时间点时直接抄
- 帧数与时间戳行数不一致时告警（索引错位的早期信号）
- 落盘 `source.json`：url / title / bvid / 原始宽高 / 时长 / 抽帧宽度 / 模式 / 抓取时间
- `KEEP_FRAMES=1` 时旧帧归档到 `frames.bak/frames-HHMMSS/`，不再无条件 `rm`
- Windows 下 yt-dlp 输出中文标题需 `PYTHONIOENCODING=utf-8`，否则写入 `source.json` 的是 GBK 乱码

**验收**：`MAXF=12` 跑一次，`wc -l frame_times.txt` = 12 = 帧数，索引时间单调递增且与 `frame_times` 一致。

### O2 图片带时间戳 + `refetch.sh`（新增 `pick-images.py`、`refetch.sh`）

- 新命名：`images/01-00-06-48-融资结构图.jpg`（序号-时-分-秒-slug）
- `pick-images.py`：按帧号选图并自动命名，`--list` 列全部帧与时间
- `refetch.sh`：读 `source.json` → 只下 ≤720P → 按文件名反解时刻 → 补回缺失/低清的图；支持 `--dry-run`、优先复用本地 `refetch.mp4`
- 旧命名图片：`check-notes.py` 只给 WARN，不判死（向后兼容）

**验收**：删图 → `refetch.sh` 补回 1920px 且文件名正确（含中文 slug 不乱码）；`check-notes.py` 回到 PASS。

### 涉及文件

新增：`scripts/check-notes.py`、`scripts/pick-images.py`、`scripts/refetch.sh`、`CHANGELOG.md`
修改：`scripts/fetch-hd.sh`、`references/summary-template.md`、`SKILL.md`、`README.md`、`AGENTS.md`

---

## v2.1 — 五类正文模板 + 数学/代码档（2026-11-19）

- 五份正文骨架：tutorial / explainer / opinion / interview / mathcode（`summary-template.md` 改为类型总入口）
- `MODE=stable` 稳定帧抽帧（`extract-stable.py`）：scene 找版面变化 → 延迟定格 → 相邻帧像素差确认已静止
- `crop-zoom.sh`：裁公式/代码区域并 lanczos 放大
- `verify-code.py`：python/bash/json/js/latex 逐块校验
- 修复：stable 抽帧只覆盖前段（先瘦身到 MAXF 再验证）

## v2.0 — GPU 真正可用（2026-11-19）

- cublas 预检 + 自动挂载 pip 版 CUDA 运行库，缺库直接走 CPU（`int8_float16` 缺库会静默挂死）
- 模型 `auto`：优先用缓存里已完整下载的模型（要求 `model.bin`）
- `transcribe.py` 新增 `--start/--end` 分段转写
- 补齐 README / AGENTS / LICENSE / requirements

## v1.0 — 初版（2026-11-19）

- 高清帧（1920）+ GPU 转写 + 合并稿 + 术语表 + 产物骨架
