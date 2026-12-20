# video-notes

把视频整理成带时间定位的 Markdown 笔记，可按需加入截图、建库检索、追问原话、比较多篇或按收藏安排学习。当前为 v4.0 Linux 发布候选，尚未正式发布。

使用时先看[技能入口](SKILL.md)。只发视频链接默认投递，明确要求总结就直接处理该片。已有笔记的查询不触发新片制作。

开发接手从 [PROJECT-STATUS](PROJECT-STATUS.md) 开始，查阅[长期决策](DECISIONS.md)和[仓库规则](AGENTS.md)。

仅制作图文稿时查看[素材预检与画质验收](references/quality.md)。优先核对最难辨认的画面，再投入全片转写。教程的文件检查通过后仍须核对原生档位和逐图证据。仅文字降级用 `--choice text`，不要求图片。

📚 [产品需求](PRD.md) · [技术架构](ARCHITECTURE.md) · [第一阶段修改方案](PHASE-A.md) · [阶段 B 方案](PHASE-B.md) · [B4 教程复现方案](B4-PLAN.md)（含规划中的能力） · [高清来源复查](B4-HD-RESULTS.md) · [B5 Excel 高清标杆计划](B5-EXCEL-BENCHMARK.md) · [B5.3～B6 九次读图与跨视频验证](B5-VALIDATION.md) · [B6.3 操作结果选帧实验](B6.3-RESULT-FRAMES.md)

本地脚本处理文件、字幕、抽帧和索引。在线取材和首次下载模型需要网络。宿主可能把选中的文字和图片交给模型，处理前核对授权范围。

## 它解决什么问题

| 常见做法 | 问题 |
| --- | --- |
| 平台自带字幕 | 常常没有；有也不带画面信息 |
| 逐帧截图人工看 | 两小时的课看一天 |
| 直接让模型看整段视频 | token 爆炸，且模型容易只记住开头 |
| 语音转写丢进模型 | 四五千行碎片稿，读稿比看视频还慢 |

这个 skill 的做法：**先降采样，再两遍读**。抽帧按「时长 ÷ 上限」自动算间隔、均匀取几十张，拼成 4×4 接触印相纸先扫结构，只对要写进笔记的数字和结论回读全分辨率单帧；转写稿按 25 秒合并成可读段落后再交给模型。

## 按视频类型出不同结构

同一套九节骨架套所有视频是错的：教程写成观点，读者拿不到命令；观点写成教程，读者被单一信源牵着走。所以正文有五套模板，先判类型再写：

| 类型 | 判断特征 | 读者拿走什么 | 模板 |
| --- | --- | --- | --- |
| 教学 / how-to | 有操作步骤、软件界面、命令 | 照着做能复现 | `summary-template-tutorial.md` |
| 科普 / explainer | 讲机制、讲原理、给数据 | 搞懂因果链 | `summary-template-explainer.md` |
| 观点 / 评论 | 有明确主张，靠论证说服你 | 判断该不该信 | `summary-template-opinion.md` |
| 访谈 / 播客 | 多人在说话，观点分散 | 知道谁说了什么 | `summary-template-interview.md` |
| 数学 / 代码 | 有公式推导、代码逐行演示 | 公式与代码的画面依据、检查结果和适用边界 | `summary-template-mathcode.md` |

## 公式与代码的核对

| 通道 | 能拿到什么 | 为什么不能只靠它 |
| --- | --- | --- |
| 画面截图 | 排版后的公式/代码原文，最接近真相 | 会被等间隔采样漏掉，且抽到的常是写一半的中间态 |
| 语音转写 | 讲解意图、变量含义、坑 | 口语没有结构信息，分式/上下标/求和范围全丢；代码标识符（`i`/`1`/`l`、`_`、大小写）必错且错得没痕迹 |
| 站方字幕 | 更准的叙述稿 | 基本不含公式 |
| UP 简介里的讲义/仓库 | 真正的原文 | 不是每支视频都有 |

math-code 计划强制使用 stable。定格候选仍须核对版面是否写完。小字可裁切放大，公式和代码按[对应模板](references/summary-template-mathcode.md)检查。语法检查不能证明语义或实际运行结果。

## 实测效果

以 110 分钟、无字幕、1080P 的 Git 教程为例（RTX 5060 Laptop 8G + i7）：

| 环节 | 传统做法 | 本 skill | 说明 |
| --- | --- | --- | --- |
| 素材准备 | — | **1 分钟** | 1080P 下载 11 秒（约 14 MB/s）+ 抽 94 帧 |
| 语音转写 | CPU 逐句 32 分钟 | **5~6 分钟** | GPU 20.8× 实时；纯 CPU 7.4× 实时 |
| 读稿 | 4577 行逐句 | **259 行合并稿** | 压缩 17 倍 |
| 读图 | 每帧一次请求 | **3 张拼图 + 5 张单帧** | 读图预算 9 次 |
| 总耗时 | 60~90 分钟 | **8~15 分钟** | 剩下的是模型读+写的时间 |

转写速度实测（`small` 模型，300 秒音频）：

| 设备 | 用时 | 倍速 | 110 分钟音频推算 |
| --- | --- | --- | --- |
| RTX 5060 Laptop `cuda/float16` | 14 s | 20.8× | ≈ 5.3 分钟 |
| CPU `int8` | 40 s | 7.4× | ≈ 15 分钟 |
| `tiny` 模型（旧流程） | — | ≈ 3× | ≈ 32 分钟 |

抽帧成本实测（32 分钟 1080P 视频）：

| 模式 | 用时 | 产出 | 适用 |
| --- | --- | --- | --- |
| `interval` | 约 40 秒 | 40 帧，均匀覆盖 | 口播、观点、科普 |
| `stable` + `MAXF=120` | **约 5 分钟** | 120 帧，全部为"已定格"版面 | 公式推导、代码演示 |

`stable` 慢在要逐候选验证稳不稳（scene 候选 5176 个 → 瘦身到 240 → 定格校验后保留 120，25 个始终未定格的被丢掉）。这是刻意的代价：宁可多花 4 分钟，也不抄一张写了一半的板书。

产物示例：`视频总结/Git-GitHub入门-BV1LwHv6LEYz/`，14 张 1920×1080 截图，终端命令逐字可读（`git config --global user.name "Mark"` 这种小字都能核对）。

---

## 版本

| tag | 内容 |
| --- | --- |
| `v1.0` | 初版：高清帧 + GPU 转写 + 合并稿 + 术语表。GPU 需要自己先把 CUDA 运行库配好 |
| `v2.0` | 自动挂载 pip 版 CUDA 运行库并做 cublas 预检、模型自动选本地缓存、scene/interval 提示修正、补齐 README/AGENTS/LICENSE |
| `v2.1` | 五类正文模板（教学/科普/观点/访谈/数学代码）、`MODE=stable` 稳定帧抽帧、`crop-zoom.sh` 裁切放大、`verify-code.py` 公式与代码校验 |
| `v3.0` | 产物闭环——`check-notes.py` 自检器、真实抽帧时间戳 + `source.json`、`pick-images.py` 时间戳命名、`refetch.sh` 按需补图 |
| `v3.1` | 准确率与边界——`--initial-prompt` 术语前导、术语表分领域包（`--domain`）、退出码语义化（低分辨率 `exit 3` 停下问人，不再静默降质） |
| `v3.2` | 可维护性——`selftest.sh` 30 秒自证、读图预算可观测、`task-template.md` 长视频派单卡、`stable` 参数经验值 |

当前开发与验收进度见 [PROJECT-STATUS](PROJECT-STATUS.md)。

## 安装

使用 4.0.0rc1 时按[独立安装与迁移](INSTALL.md)试装。当前范围见[5b 验收报告](V4.5-RC1.md)。不要直接覆盖已安装的技能。

开发者从仓库根目录生成独立交付文件，输出目录应位于仓库外。将下列三个文件一起交付，另附 INSTALL.md。

```bash
set -eu
OUT=$(mktemp -d)
python3 package.py build "$OUT/video-notes.zip"
cp package.py INSTALL.md "$OUT/"
(cd "$OUT" && sha256sum package.py video-notes.zip > SHA256SUMS)
echo "$OUT"
```

以下仓库命令从项目根目录运行，使用 Python 3.10+。从其他工作区操作请按[环境初始化](SKILL.md#从当前工作区执行)使用技能绝对路径。

| 工具 | 用途 | 检查 |
| --- | --- | --- |
| `yt-dlp` | 下载视频/音频/字幕 | `python3 scripts/downloader.py` |
| `ffmpeg` + `ffprobe` | 抽帧、拼图、探测分辨率 | `ffmpeg -version` |
| Python 3.10+ | 转写与合并脚本 | `python3 -V` |
| `faster-whisper` | 语音转写（可选，有站方字幕时不需要） | `python3 -c "import faster_whisper"` |
| `PyYAML>=6` | 发布与读取 YAML 文件头 | `python3 -c "import yaml"` |
| `Pillow` | 稳定帧和图片解码 | `python3 -c "from PIL import Image"` |

```bash
python3 -m pip install -r requirements.txt   # 包括下载器、转写、Pillow 和 PyYAML
python3 scripts/downloader.py                # 打印实际版本和可执行文件位置
```

仅安装下载器可运行 `python3 -m pip install -r requirements-download.txt`。项目锁定本次实测的 2026.10.26，下载前检查精确版本。优先使用显式指定的 `VIDEO_NOTES_YTDLP` 可执行文件，其次是项目 `.venv` 中的 yt-dlp，最后使用 PATH。版本不同或缺失时退出 2。先检查实际调用路径，在对应环境安装锁定版本。本地视频和字幕不依赖下载器。

### 有 NVIDIA 显卡时再加一步

不用装完整 CUDA Toolkit，也不用改 PATH，装 pip 版运行库即可：

```bash
python3 -m pip install -r requirements-cuda.txt
# = nvidia-cublas-cu12 + nvidia-cudnn-cu12 + cuda-runtime + cuda-nvrtc
```

脚本启动时会把 `site-packages/nvidia/*/bin` 自动挂进 DLL 搜索路径，并在日志里打印：

```
[asr] CUDA 运行库 6 个目录已挂载（cublas=OK）
[asr] 完成 119 句 / 覆盖 300s / 用时 14s (20.8× 实时)  model=small dev=cuda
```

没装 CUDA 库时会打印一行提示并静默走 CPU，不会报错中断。

> 少了这一步，CTranslate2 会报 `Library cublas64_12.dll is not found or cannot be loaded`；
> 更坑的是 `int8_float16` 分支会**静默挂死**（不报错、不出结果）。脚本现在会先检测 cublas 是否存在，
> 缺失就直接跳过 CUDA 分支，不会卡在挂死的路上。

> 模型下载：脚本默认把 `HF_ENDPOINT` 指向 `hf-mirror.com`（国内直连 huggingface 常超时）。
> `--model auto` 会**优先使用本地已缓存的模型**（medium > small > base > tiny），缓存缺位才下载。

---

## 使用

### 按请求选择入口

| 你说 | 操作 |
| --- | --- |
| “把这个 BV 放进稍后看” | [只投递](references/queue.md)，返回 ID |
| “只处理我选中的两条” | 逐条认领指定 ID，独立制作并核验 |
| “现在总结这段录屏” | [直接制作](references/production.md)，按计划预检画质 |
| “在我的库里找讲连接的课程” | [检索](references/library.md#检索与查重)并区分同名概念 |
| “这条公式出自哪一节” | [追问](references/followup.md)，需要原话时核对相交转写 |
| “比较这三篇”或“按收藏安排学习” | [跨片综合](references/synthesis.md)，默认只读 |
| “标成在读并记录问题” | [学习记录](references/library.md#学习记录与统计)，核对笔记标识和指纹 |

### 手动执行

在独立 Bash 会话把 SKILL 设为技能根目录的绝对路径，执行[入口初始化](SKILL.md#从当前工作区执行)。依次按[单篇制作](references/production.md)中的准备、计划、文字依据、暂存和发布步骤操作。按实际素材选[字幕或转写](references/speech.md)，默认不保存私人转写存档。

转写脚本常用参数如下。

| 参数 | 作用 |
| --- | --- |
| `--model auto` | 默认。优先用缓存里最大的模型 |
| `--model medium` | 强上 medium（中文术语识别更准，耗时约为 small 的 2~3 倍） |
| `--device cpu` | 强制 CPU，显卡被别的任务占着时用 |
| `--window 25` | 合并稿每行覆盖的秒数；口播密可以调 30，快节奏演示调 15 |
| `--start/--end` | 只转指定区间 |
| `--initial-prompt "……"` | 术语前导，源头减少谐音错字；一行、只放专名、≤60 字 |
| `--domain 数学` | 只套用术语表里匹配的节（「通用」始终套用），避免跨学科误替换 |
| `--glossary FILE` | 换一份术语表 |

参见[各阶段退出状态与恢复](references/production.md#失败恢复)。不同命令的退出码含义不同。

## 产物结构

```
视频总结/<短名>-<来源ID>/
├── index.md                # 或 <标题>-视频总结.md
├── images/                 # 仅图文稿
├── images.json             # 逐图记录
├── frames_index.txt        # 有抽帧时记录原片时间
├── source.json             # 公开来源与可用尺寸
├── plan.json               # 本次计划
└── publication.json        # 发布标识和摘要
```

保留发布目录和相对路径。只清理任务登记且身份一致的临时文件，原始输入只读。

#### 来源标识与旧稿预览

发布时自动写入 YAML 文件头，不需要建库。可在暂存稿里填写 title、domain，以及文本列表 topics、concepts、prerequisites、tags。未测阅读时间保留 null。文件头仅放可公开的信息，未知字段会保留，注释和排版可能变化。使用 PyYAML 安全读取，拒绝重复键、别名、未闭合或超过 65536 字符的文件头。旧稿和未知版本均不自动改写。

```bash
python3 scripts/metadata.py "库/课程/index.md" --library "库"
# 仅在人工核实来源后执行。示例 BV 和分集需换成实际值
python3 scripts/metadata.py "库/课程/index.md" --library "库" --confirm-source bilibili:BV1234567890:p2
```

不加确认参数只读。可省略 --library 单独检查 index.md 或 *-视频总结.md。JSON 中 ok 表示两个标识齐全，pending 表示待确认，unsupported 表示未知版本。记录冲突退出 1。确认仅新增库内 .video-notes/mappings/ 文件，保留原稿。支持 bilibili:BV号:p分集、youtube:视频ID、local:完整SHA256。相同标题不会自动合并。不要用私人路径代替本地摘要。

用 [补图与修订流程](references/quality.md#图片路径与补图) 另建版本，纯文字同样支持。已有映射时给 refetch.sh 加 --library "库"。修订仍需原来源记录。

#### 可选本地知识库

```bash
python3 scripts/library.py --library "知识库" init
# 将选定的单篇目录副本放到 知识库/Videos/ 下
python3 scripts/library.py --library "知识库" --json scan --dry-run
python3 scripts/library.py --library "知识库" index
python3 scripts/library.py --library "知识库" search "合并数据"
```

使用 Python 标准库 SQLite。按[知识库指南](references/library.md)映射现有目录、查重、查看章节和重建。给组装脚本显式传 --library 才在发布后更新索引。

要查某个操作出自哪一节，先用 `search "连接" --per-note --limit 3`，再用 `followup NOTE_ID --chapter 1` 核对。详见[单篇分段追问](references/followup.md)，包含私有转写、来源失效和证据冲突的处理。

按[跨片比较与路线指南](references/synthesis.md)用 compare 核对多篇结论的出处。运行 `python3 scripts/library.py --library "知识库" route` 预览收藏的学习顺序、已读课程与前置缺口。

按照[通用 Markdown 导航](references/library.md#通用-markdown-导航)确认领域、专题及概念别名。更新索引后，运行 `python3 scripts/library.py --library "知识库" navigate --dry-run` 预览，确认后改用 `--apply`。打开 `知识库/Navigation/index.md` 即可离线浏览。旧版索引首次运行 index 时自动重建。

按 [Obsidian 中文指南](references/obsidian.md)试读[两篇原创练习](examples/obsidian/Vault)，或用 obsidian 子命令预览导出到新库或已有库的指定子目录。

用 `python3 scripts/library.py --library "知识库" progress NOTE_ID` 查看单篇阅读状态，明确要更改时带上刚读取的 `--if-match` 指纹和 `--status reading --favorite` 标为在读并收藏。用 `python3 scripts/library.py --library "知识库" stats` 查看各状态、领域和最近阅读。详见[学习记录与统计](references/library.md#学习记录与统计)。私人记录保存在 Learning，迁移时请一并备份。

先运行文件自检，再核对正文、逐图证据和原目标。

```bash
python3 scripts/check-notes.py "视频总结/<短名>/<标题>-视频总结.md" --work "<素材目录>"
# PASS / FAIL + 量化数字；退出码 1 表示有硬伤
```

---

## 投递队列（可选，跨工作区）

浏览器按钮只投递链接。切换工作区后，指定要处理的条目，笔记默认发布到该工作区的 `视频总结/`。

**队列是全局的，不在工作区里**：

```
%USERPROFILE%\.dsh\video-notes-hook\
├── queue.jsonl     # 每行一条 {"id","ts","url","title","status"}
├── hook.log        # 启动与入队日志
└── token.txt       # 32 位校验串
```

代码在仓里（`webhook/`），数据在仓外——换工作区、删工作区都不影响队列。数据目录可用环境变量 `VIDEO_NOTES_QUEUE_DIR` 覆盖。

命令行用 `python3 scripts/queue.py list --json` 查看待办。投递、指定 ID 处理、回写与中断恢复见[队列指南](references/queue.md)。

浏览器侧（Edge + 篡改猴）：把 `webhook/bili-notes.user.js` 里的 `__TOKEN__` 换成 `token.txt` 的内容，装进篡改猴后 B 站视频页右下角会出现「📝 提取笔记」。

服务侧只需一处：

```powershell
# 常驻 + 看门狗（登录启动，每 2 分钟检查一次，挂了自动拉起）
schtasks /query /tn dsh-hook-server
curl.exe http://127.0.0.1:8765/health      # {"ok":true,"queue":"…","pending":7,"done":14}
```

---

## 制作约束

按[抽帧预设](references/presets.md)执行，录屏默认 1920 宽，数学和代码强制 stable，长视频不用 scene。模型读图累计拼图 ≤3、单帧 ≤6、裁切 ≤4、合计 ≤9 次，重看也计入。发布后核对文件、内容及原目标，再决定是否结单。

## 目录

| 路径 | 作用 |
| --- | --- |
| `SKILL.md` | 意图分流、环境初始化和制作底线 |
| `CHANGELOG.md` | 每个版本改了什么、怎么验收 |
| `scripts/fetch-hd.sh` | 下载 + 抽帧（`interval`/`scene`/`stable`）+ 真实时间戳索引 + `source.json`，按登记清理下载副本 |
| `scripts/extract-stable.py` | 稳定帧提取：scene 找版面变化 → 延迟定格 → 相邻帧对比确认已静止 |
| `scripts/pick-images.py` | 按帧号选图并生成带时间戳的文件名 |
| `scripts/check-notes.py` | 成品自检器：图片/图注/时间轴/清理/出处，PASS/FAIL + 量化数字 |
| `scripts/refetch.sh` | 按视频流时间补回缺图，升级画质需另建修订，见[路径与补图](references/quality.md#图片路径与补图) |
| `scripts/crop-zoom.sh` | 裁公式/代码区域并放大；`--info` 给四块坐标，`--quadrants` 切四块 |
| `scripts/verify-code.py` | 校验 Markdown 里的代码/LaTeX 块（python/bash/json/js/latex） |
| `scripts/transcribe.py` | GPU 自适应转写（自动挂 CUDA DLL、自动选缓存模型），产逐句稿/合并稿/SRT |
| `scripts/merge-transcript.py` | 已有转写稿的后处理：按窗口合并 + 术语替换 |
| `scripts/glossary.py` | 术语表读取/替换的共用实现（分节筛选、长词优先） |
| `scripts/assemble-notes.sh` | 建产物目录、搬索引、清理、校验引用 |
| `scripts/selftest.sh` | 30 秒自证：造坏样本，确认校验器真能抓到 |
| `scripts/queue.py` | 全局投递队列的读写（`path`/`list`/`add`/`done`/`fail`），换工作区照样能用 |
| `webhook/hook_server.py` | 本机 `127.0.0.1:8765`，接浏览器按钮投递，写全局队列 |
| `webhook/bili-notes.user.js` | 篡改猴脚本模板（`__TOKEN__` 换成数据目录里的 token） |
| `webhook/start-hook.bat` | 手动启动服务（正常由计划任务保活） |
| `references/task-template.md` | 长视频派子代理用的任务卡（可选） |
| `references/glossary.md` | ASR 系统性错词替换表，按「通用 / 数学建模 / Git / 视频」分节 |
| `references/presets.md` | talk / screen / board / math-code 四档抽帧参数 |
| `references/summary-template.md` | 类型总入口 + 共用硬规则 + 自检命令 |
| `references/summary-template-*.md` | 五类正文骨架（tutorial / explainer / opinion / interview / mathcode） |
| `requirements.txt` / `requirements-cuda.txt` | 基础依赖 / GPU 依赖 |

## 术语表

`references/glossary.md` 用 `错 => 对` 一行一条，按 `## 二级标题` 分节：

```
## 通用（所有领域都套，含产品名）
Gate Hub => GitHub
Cloud Code => Claude Code

## Git 与命令行
Gate => Git
```

两种用法：

- **全量套用**（默认）：所有节都生效，适合懒人。
- **按领域套用**：`--domain 数学` 只取「通用」节 + 标题含「数学」的节。数学课不会被 Git 的词表误伤，换学科也不用重写整表。

再加 `--initial-prompt "考研线性代数：伴随矩阵 特征值 秩"`，把术语提前到 ASR 之前——这是全案里唯一零时间成本的准确率提升。

转写和合并脚本都会自动套用，长词优先（英文按词边界匹配，避免 `Gate` 吃掉 `Gate Hub`）。确认需维护词表时再写入系统性错词。**画面里出现的字永远优先于替换表。**

## 已知限制

- 站方无字幕且音频很长时，ASR 仍是主要耗时；这版已经把 110 分钟压到 5~6 分钟（GPU）。
- `scene` 抽帧对空镜/转场密集的视频不友好（转场会吃掉配额），默认用 `interval`。
- 当前高清入口只支持匿名探测和用户明确提供的有权处理的本地文件，不自动读取浏览器或 cookies.txt。参见[旧版同片复查](B4-HD-RESULTS.md)和[授权范围](B4-HD-RETEST.md)。
- 纯口播视频的"有用信息"密度低，抽帧可以再稀一些。
- B 站实际可取画质因视频、分集和访问条件而异。

## 维护

按 [AGENTS.md](AGENTS.md) 核对变更、回归、提交与推送授权。

## License

MIT

### 离线验证
运行 `bash scripts/selftest.sh` 和 `python3 -m unittest discover tests`。Bash 入口按 PYTHON（显式指定时只用此项）、python3、python 选择 3.10+。stable 和成品 JPEG 解码需要 Pillow，有字幕可跳过 faster-whisper。verify-code.py --strict 对内容错误、缺检查器（含 YAML）和异常分别返回 1、2、3。LaTeX 只检查配对。

### 任务计划
在新路径运行 `python3 scripts/plan.py quick tutorial > task-plan.json`，再用 `PLAN=task-plan.json bash scripts/fetch-hd.sh URL WORK`。写作先读 WORK/plan.json，校验传 --work WORK。quick 目标 5（1～5）、standard 目标 14（10～15）、deep 目标 20（1～20），少于目标在 images.reason 记录证据不足原因。纯访谈用 interview --zero。每次读图追加 WORK/readlog.txt，拼图 3、单帧 6、裁切 4、合计 9 次封顶。math-code 强制 stable。无计划时沿用旧参数。

投递只入队。claim 按行号或 ID 将 pending 改为 processing，打印稳定 ID。恢复时用 list --all --json 找到原 ID，按 ID 回写。队列损坏时按报错行号修复，勿跳行重写。更新脚本后重启现有 webhook 进程以启用共享锁。

### 阶段 B 离线核对
将参考稿与评测结果保存在仓库外或忽略的 `.eval/`。参考稿为有序、不重叠的 JSON 数组，每句如 `{"start":3,"end":6,"text":"不要超过-1.5%","key":true,"numbers":["-1.5%"],"negations":["不要"]}`。纯静音用空字符串。时间单位为相对视频起点的秒。

```bash
python3 scripts/transcribe.py INPUT.m4a --out .eval/base --model tiny --device cpu --lang zh --beam 5 --diagnostics
python3 scripts/score_asr.py .eval/ref.json .eval/base/transcript.diagnostics.json
python3 tests/test_timing.py
```

每组用新目录，只改变一个变量（--no-vad、--initial-prompt 或模型）。诊断包含本地原文和提示词，不要公开。评分按整段计算原始和术语替换后的 CER。逐句列出时间相交的识别段，命中为归一化后包含完整原句；最长漏段仅统计无识别段相交的连续标注句。长段跨句、数字与否定词仍需人工复核。退出 1 需复核内容，2 表示缺少输入或工具。无异常也不能替代人工质量验收。

### 私有转写存档和阅读对照
仅在用户选择保留转写时启用。归档到已有的私有目录，放在成品和仓库外。第二个输入可以是 `transcript.diagnostics.json`（原文与术语替换结果分栏）或 `transcript.txt`（仅处理后文本，配合来源标记区分已核对字幕）。一次只输出时间相交的片段，单位秒，左闭右开。缺存档或无匹配返回 1，改查正文时间轴和截图。

```bash
python3 scripts/evidence.py PRIVATE/transcript.jsonl --store WORK/source.json WORK/transcript.diagnostics.json
python3 scripts/evidence.py PRIVATE/transcript.jsonl --range 1808 1809
python3 scripts/reading_trial.py OLD/index.md NEW/index.md --logs OLD_WORK/readlog.txt NEW_WORK/readlog.txt
```

先为同一视频写下章节、必要画面和问题，再用相同素材生成 standard 与分层版。读者只看其中一版，记录从开始到读完的分钟数，闭卷按同一组题评分。用 `--observations FILE` 传 JSON，如 `{"standard":{"minutes":12,"correct":4,"questions":5},"layered":{}}`。另可登记 missed_steps、input_tokens、output_tokens、peak_context、interventions，均为实测计数。未知输出 null。两版共用证据时注明共享，不要重复计费。
