# 变更记录

按优化方案 <`video-notes-优化方案.md`> 分批落地。每批独立提交、独立验收。

---

## 2026-12-19 · B6.3 离线候选原型

- 新增独立结果帧 CLI 和合成回归。保留操作原图，按实际时间去重、比较局部变化和后续稳定性，检测明显跳转。普通计划与发布检查保持不变。
- 专项 7 项、全量 41 项、90 秒源时间核对和 5 项自检通过。两组合成提交得到候选，另五组弃选。旧图仅作字段复查，新片增益未测。见 [实施记录](B6.3-RESULT-FRAMES.md#9-离线实施记录)。

## B5.3 至 B6.2 · 高清录屏工程验证

- [验证记录](B5-VALIDATION.md)更新两次回放、Excel 和 Inkscape 独立制作、Linux SVG 复现及编辑后画面局部对照。保留默认选帧方式与读图预算，用户试读未测。

## B5 第二批 · 高清第三版与试读准备

- [执行记录](B5-EXCEL-BENCHMARK.md)补齐工作簿对象、明细和加载结果，完成 20 张原图发布与 32 次读图成本记录。两版离线副本与原件摘要通过核对。
- 仓库外准备独立发放的阅读包、闭卷题、合成练习及评分材料。34 项回归和 5 项自检通过。Excel 预演和两组独立试读待执行。

## B5 第一批 · Excel 标杆读图校验

- plan.py 的 --b5-excel 仅用于指定教程第 1 P 的原目标制作。保留全部读图次数、分项及合计超额，仅将预算超额降为警告。复查时用 --budget-log 指向评测目录的原始日志。
- 同一份 16 次记录验证普通任务发布失败、标杆报告总超额 7 次并发布。缺失或空日志、错误分集、缺图拒绝发布。34 项回归和五项自检通过。

## B5 · Excel 标杆制作与对照试读计划

- [计划](B5-EXCEL-BENCHMARK.md)放宽标杆读图次数并逐次记录成本，列出发布校验前置项。新增 [B5 试读表](references/b5-reading-trial.md)，分开记录闭卷理解、独立操作、求助与新旧版差异。
- 已检查相对链接、表格列数和分阶段发放顺序。专用校验尚待实现，本次未改变普通任务预算，未开展试读。

## B4.4.1 · Excel 实片解码和四点复查

- [实测记录](B4-HD-RESULTS.md)补充两次匿名获取 1080P 的源尺寸、时间与画面对照。验证 39 张截图尺寸及时间，比较两次 46:04 字节一致性。15:00 和 46:08 补足关系与公式证据，独立操作仍未测。
## B4.4.1 · 锁定下载器并在联网前核验版本

- requirements.txt 引入单独的下载依赖文件。统一下载器入口，优先使用显式路径或项目虚拟环境。匿名探测、补图、取帧及复测共用版本检查和隔离选项，来源记录保留实际版本。本地输入免检。
- 验证旧版、缺失、正确版本及本地输入。33 项离线回归（含 90 秒时钟样本）、五项自检通过；系统 2026.03.17 保持不变。

## B4.4.1 Windows 历史日志与版本对照

- [核对原运行日志并隔离复测](B4-HD-RESULTS.md)。三条视频在 yt-dlp 2026.10.26 下均列出 1080P，2026.03.17 仅选到 480P。未下载媒体或变更系统依赖。

## B4.4.1 旧版高清来源复查

- [同片对照](B4-HD-RESULTS.md)确认历史源尺寸，记录三条视频的匿名选档结果。修正自动发现 Cookie 的旧说明，补充本地原片使用步骤。90 秒本地合成高清样本得到 6 帧、6 条时间记录。

## B4.4.1 第二批 · 高清来源与实际解码

- 新增 hd_retest.py，指定匿名第 1 P 或只读本地来源，显式查询字幕目录，在 46:04 验证解码并记录待复核项。修复实验路径含上级目录时的参数错误。
- [本轮复查](B4-HD-RESULTS.md)未取得 1080P，按计划停止。合成高清样本验证取帧、档位选择、时间轴异常与取消，31 项回归和五项自检通过。

## B4.4.1 第一批 · 投递与来源隐私

- CLI、投递服务与素材探测共用公开链接处理，保留分 P，移除访问参数、身份信息和片段。投递日志只记录任务 ID。旧队列不主动改写。
- 用模拟访问参数核对入队结果、终端与日志，验证歧义分集被拒绝。执行离线回归、90 秒样本与五项自检。

## B4.3 · 同教程四点复查

- 新增 frame_trial.py 保留原生帧和固定阅读宽度对照，补图记录解码时间。见[实验记录](B4-RESULTS.md)。两档均只完整辨读金额，高清和独立操作未测。
- 验证两档实片四点、两张补充帧和离线样本尺寸与时钟，运行回归和五项自检。

## B4.1 第二批 · 统一选源和修订

- 匿名探测与只读本地输入共用获取和补图流程。按目标选档，实测源尺寸，弹幕排除，低清保留待选择。支持仅字幕文字路径及新目录修订。
- 离线验证多档候选与实取不符、分集和起点冲突、原片哈希、手改正文、修订发布与移动后对照。执行全套回归和自检。

## B4.1 第一批 · 文件与画质分开验收

- plan 记录目标与本次选择，选图写入 images.json，发布校验逐图尺寸、时间、摘要和图注，队列复核原目标。文字降级可零图保存。
- 复现并修复 480P 冒标 1080P，覆盖原生高清未核实、旧片源未知及文字降级拒绝结单。运行离线回归、90 秒时钟样本和五项自检。

## 未发布 — 产品与架构设计

- 新增 [第一阶段修改方案](PHASE-A.md)，记录文件误删、校验误报、档位冲突和队列更新的复现结果及分批验收条件。在临时目录运行默认与指定 python3 的自检、图片和代码检查、组装及队列读写样例，核对文档链接。本次仅修改文档，修复待实施。
- 新增 [产品需求](PRD.md) 和 [技术架构](ARCHITECTURE.md)，从 README 提供入口。记录成本优先级、分层阅读、本地检索与可选 Obsidian 集成。未改变运行逻辑。
- 验收方式：检查文档链接与需求编号，对照当前脚本确认已实现功能和规划分开描述。

## v3.3.1 — 队列可删（2026-12-10）

新增 `scripts/queue.py rm`：

```bash
python scripts/queue.py rm 15                        # 按行号或 id
python scripts/queue.py rm --match 数维杯 --dry-run    # 按标题/URL 子串，先列不删
python scripts/queue.py rm --match 数维杯              # 真删
```

删除前自动备份成 `queue.jsonl.bak-<时间戳>`，删错了直接拷回来。

首用：清掉队列里 11 条「数维杯」（10 条已完成历史 + 1 条从 11-20 一直 pending 的完整跟练），保留今天投的 6 条美赛与早先 4 条（Git / Anthropic / 拉普拉斯两讲）。21 条 → 10 条，pending 7 → 6，`/health` 同步。

---

## v3.3 — 队列跨工作区（2026-12-10）

起因：用户要换工作区。原先把队列和服务放在 `<工作区>\.webhook\`，换个目录就找不到队列，数据还跟代码混在一起。

### 数据外置（与工作区无关）

```
%USERPROFILE%\.dsh\video-notes-hook\
├── queue.jsonl     # 投递队列
├── hook.log        # 启动/入队日志
└── token.txt       # 校验串（迁移时原样保留，已装的篡改猴脚本不用重装）
```

数据目录可用 `VIDEO_NOTES_QUEUE_DIR` 覆盖（自测、开第二条队列）。仓里不放任何队列数据。

### 代码入仓 `webhook/`

- `hook_server.py`：数据目录改为全局路径（启动时 `makedirs`）；入队记录加 `id`（8 位）；`GET /health` 现在返回 `queue` / `data_dir` / `pending` / `done`。
- `bili-notes.user.js`：改成模板，`__TOKEN__` 由安装时替换，避免把校验串提交进 git。
- `start-hook.bat`：从 `%~dp0` 起服务，打印队列位置。

### 新增 `scripts/queue.py`

```bash
python scripts/queue.py path                      # 任何 cwd 都打印同一份路径
python scripts/queue.py list [--all|--json]
python scripts/queue.py add URL --title 标题
python scripts/queue.py done 15 --out 视频总结/xxx   # 行号或 id
python scripts/queue.py fail 15 --note "缺 yt-dlp"
python scripts/queue.py migrate                   # 给老记录补 id
```

- 写队列用临时文件 + `os.replace`，不原地改。
- 被管道捕获时强制 UTF-8 输出（Windows 默认 GBK 会让中文变乱码，这次实测踩到）。

### 文档

`SKILL.md` 新增「队列模式（跨工作区）」一节（触发词、命令、产物落在当前工作区），资源表补 4 行；`README.md` 补「投递队列」章节与目录表；`AGENTS.md` 加一条「队列数据不进仓」。

### 验收

| 项 | 结果 |
| --- | --- |
| `C:\Windows\Temp` 下 `queue.py list` | 打印 `…\.dsh\video-notes-hook\queue.jsonl`，7 条 pending |
| `curl /health` | `{"ok":true,"pending":7,"done":14}` |
| 错误 token POST | 403 |
| 旧队列迁移 | 21 行原样搬过去，补 id 21 条 |
| `selftest.sh` | PASS 5/5（第 5 条验「换 cwd 仍读到同一队列」） |
| 旧 `.webhook\` | 只留转发 `start-hook.bat` + `读我.txt` |

---

## v3.2.1 — fix: 图片时间戳取整（2026-11-20）

`pick-images.py` 之前用四舍五入算时间戳：索引 `387.6s` → `06:28`，而 `frames_index.txt` 与图注都是截断的 `06:27`，造成自检 WARN、补图时也对不上。改为 `int(exact)` 截断，三处一致。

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

### 2026-12-17 A1
- fetch 仅创建新 WORK。用 task.py stage WORK DEST 创建暂存目录，选图和补图仅写 STAGE。清理按任务身份、文件元数据和保留标记执行。
- python3 -m unittest discover tests 覆盖原件哈希、冲突、链接、低清、中断、手改与保留。

### 2026-12-17 A2
- 统一解释器，严格区分检查未执行与内容错误，完整解码 JPEG，稳定性比较失败停止。离线测试覆盖缺解释器、ffmpeg、Node、YAML、坏图、语法错误及图注错位。

### 2026-12-17 A3
- plan.py 分离档位、类型、采样和读图预算。测试三档目标、越界、零图访谈及数学稳定帧。

### 2026-12-17 A4
- assemble-notes.sh WORK STAGE 检查正文和附件，通过后写 publication.json 并原子发布。done 必须提供匹配来源与哈希的成品目录。
- 回归两种正文缺图、坏代码、发布后重试、手改保护、队列缺产物及来源冲突。

### 2026-12-17 A5
- webhook 与 CLI 共用跨进程锁，锁内重读、同目录临时文件原子替换。claim 返回稳定 ID，创建 WORK 前传入 VIDEO_NOTES_TASK_ID。
- 验证双进程争抢、删除前序行后按 ID 完成、并发追加 8 条、损坏行拒写及模拟 webhook 投递。

### 2026-12-17 阶段 A 集成回归
- 修复 CPU 入口变量、同名 queue 模块遮蔽、PyAV 版本冲突、转写时间越界及覆盖旧稿。修正 PLAN 和 stable 初始化顺序，抽帧时间戳不齐时拒绝交付。补充未闭合围栏与公式检查、补图依赖检查、裁切拒绝覆盖。
- 90 秒本地合成回归详情见 PHASE-A.md §5，中文 tiny 结果仍有漏识别。

### 2026-12-17 阶段 B 方案
- 新增[单篇质量修改方案](PHASE-B.md)，安排中文逐句评测、原帧时间对齐、阅读成本对照及 GPU 和在线实测。本次仅改文档。
- 13 项回归与 5 项离线自检复跑通过。用帧号编码的 10 fps 合成源复测 interval 滤镜，首帧标注 0 秒，实际取自 1.9 秒，纳入待修复用例。

### 2026-12-17 B1 · 先测量
- 新增可选本地诊断、逐句与全篇评分、源帧编号对照。模拟测试覆盖句中缺失、术语误改、重复与静音。详见 README。
- 失败基线。阶段 A 的重复合成音频，90 秒含 13 段完整原文，尾部不足一段未标注。tiny CPU int8、zh、beam 5，基线零输出，关闭 VAD 后出现重复，单加提示也重复，完整句命中均为 0/13。相对完整 13 段参考的 CER 分别为 100%、100%、230.34%，耗时 12.3、12.1、13.4 秒。合成压力样本不用于选型。
- 时间审计按预期退出 1。90 秒 10 fps 抽 20 帧，首帧 1.9 秒标成 0，末帧 77.9 秒标成 76，缺最终配置。真实中文与独立复验、未缓存的 small、GPU、线上样本及跨平台待测。

### 2026-12-17 B2 · 原帧时间
- interval 按分段中点选择原帧，源解码时间基换算到秒，统一从首帧起算。screen 计划改用 interval。stable 记录实际抓帧时间。用 python3 tests/test_timing.py 输出逐帧对照。
- 通过。90 秒测试取满 20 帧，首末为 2.3 和 87.8 秒，20 帧索引误差均为 0。另验 6 秒短片、30000/1001 fps、起点偏移 7 秒与静态画面。授权线上样本匿名访问 852×480，中文标题正常，单集 3574.76 秒，64 帧 / 4 拼图。
- 局限。匿名无站方字幕，480P 小字待核对。未测试 GPU 和其他平台。

### 2026-12-17 B2 · 中文证据复核
- 新增已核对 SRT 导入、争议片段单次重试、原片时间还原、相交重复候选合并和存疑记录。原稿只读。见 SKILL.md 中文证据核对。
- 实测同一授权教程 00:00 和 30:00 起各 90 秒，CPU int8、zh、beam 5、VAD 开、无提示。tiny 首段 Power BI 误识别，第二段把 1384 读作 13814。small 两处与画面或上下文相符。30:05～30:12 局部重试还原到 30:07.1～30:10.7，1384 与 30:08 原画面相符。该项只计数字复核。测试字幕导入、时间还原、重复与拒绝二次重试。
- 未通过整体中文质量验收。缺独立人工逐句参考稿，真实 CER、独立片源复验及 CUDA 对照待测。保留默认模型。

### 2026-12-17 B3 · 分层阅读实验
- 更新教程和任务卡，新增私有 JSONL 存档、区间取回和双版本阅读指标。README 提供调用方式，PHASE-B.md §5 逐项记录 P01～P08。
- 通过。授权 59 分钟教程两版各 14 图，移动后校验与时间查询通过。共读图 9 次。Linux 隔离 HTTP 投递和认领通过。未发布任何真实样本、转写或访问凭据到仓库。
- 未通过或待测。低清无法核对部分菜单与公式。阅读时长、正确率、跨样本质量、GPU、Windows 和 macOS 待验证。

### 2026-12-17 阶段 B 总体反馈
- 汇总截图不可读的用户反馈、匿名画质限制、P01～P08 证据和下一轮验收条件。明确浏览器与大会员均为可选项，匿名和本地素材路径独立可用是下一轮设计目标。
- 仅更新文档。核对相对链接、实验记录与脚本现状，未新增登录或会员实测。

### 2026-12-17 B4 教程复现方案
- 新增[从读者操作结果倒推的实施方案](B4-PLAN.md)和[四点试读表](references/b4-reading-trial.md)，区分文件完整、来源画质、文字辨读和独立复现。仅更新文档。
- 复跑 21 项回归、5 项自检均通过。临时合成样本复现 480P 放大后误标 1080P 仍通过检查。真实高清同帧对照与读者实操尚未执行。

### B4.4 高清复测计划
- 新增[高清片源复测与关键操作补全](B4-HD-RETEST.md)，分开记录同帧画质、操作补帧与独立试读。核对文档链接、命令参数和 Bash 示例语法。仅更新计划，高清与实操仍待测。

### B4.4.1 账号授权可行性验证计划
- 更新[高清复测计划](B4-HD-RETEST.md)，优先验证已有普通账号，分别记录播放器实播、项目解码和字幕结果。保留本地高清独立路径。仅调整文档，未接入账号或验证高清。

### 2026-12-18 B5 Excel 高清标杆计划
- 新增[第三版制作与试读计划](B5-EXCEL-BENCHMARK.md)。优先核实工作簿明细展开及加载结果，保留原版，独立试读后再评估通用选帧。仅更新文档，检查本地链接、样本路径与公式引用。

### 2026-12-18 B5 试读与九次读图验证计划
- 新增[后续验证计划](B5-VALIDATION.md)，将独立读者试做、已知时间点回放和未知时间点复做分开判定。核对预演评分依据、预算构成与文档链接。本次仅更新计划，未开展实测。

### 2026-12-18 调整 B5.3 至 B6 的执行顺序
- Excel 高清第三版作为用户认可的质量参照。暂缓桌面 Excel 预演和用户试读，保留未测状态。[下一阶段](B5-VALIDATION.md)先做九次回放、自主定位与 Linux 新样本复验，用户验证留给合适的新视频。本次只修改计划，核对文档链接和阶段依赖。

### 2026-12-19 B6.3 操作结果选帧计划
- 新增[九次读图内的后续候选实验](B6.3-RESULT-FRAMES.md)，规定未参与选参的新片、同片对照、逐项判分和停止条件。核对历史成绩、预算与文档链接。本次仅修改计划，未更改默认流程或运行新实验。

### 2026-12-19 项目记忆与 B6.3 执行交接
- 新增[项目状态](PROJECT-STATUS.md)与[长期决策](DECISIONS.md)，在 README 和 AGENTS 设置入口，修正 Linux 回归命令。补充 [B6.3](B6.3-RESULT-FRAMES.md) 的输入输出、弃选规则、测试与隔离制作说明。
- 文档交接基线为 34 个回归、5 项自检与 167 条历史归档校验通过。候选脚本和真实新片对照尚未实施。

### 2026-12-19 B6.3 首片对照准备
- 新增[首片对照清单](B6.3-FIRST-TRIAL.md)，同步交接入口，明确封存、两组预算、逐项归因与复验条件。核对脚本摘要、七组记录和历史归档。仅更新文档，未执行新片对照。
