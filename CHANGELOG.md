# 变更记录

按优化方案 <`video-notes-优化方案.md`> 分批落地。每批独立提交、独立验收。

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
