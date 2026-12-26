# 命令行手册

从仓库根目录执行。使用已安装的技能时请按 [SKILL.md](../SKILL.md) 设置路径。

## 从源码安装

Linux 首次安装时在可信克隆中选择 `bash setup.sh codex` 或 `bash setup.sh dsh`。脚本使用 [runtime.sh](../scripts/runtime.sh) 选择 Python 3.10+，需要 Bash 4.3+、venv、ffmpeg 和 ffprobe。默认通过 pip 安装 Pillow 和 PyYAML。离线安装、升级与回退见 [INSTALL.md](../INSTALL.md)。

| 项目 | 默认位置 | 路径设置 |
| --- | --- | --- |
| Codex 技能 | `~/.codex/skills/video-notes` | CODEX_HOME |
| DSH 技能 | `~/.dsh/skills/video-notes` | DSH_HOME |
| 独立环境和本次构建的 ZIP | `~/.local/share/video-notes/env-XXXXXXXX/` | XDG_DATA_HOME |

安装器不修改 shell 配置。请保存输出的 SKILL 和 PYTHON 两行，以便在新的 Bash 会话中执行。宿主会话要使用输出的绝对路径。自检验证核心脚本和隔离队列，不含在线下载、转写、模型或宿主调用测试。

目标已存在时先停下核对，勿直接合并。安装中断后，本次环境可能保留在「独立环境」打印的目录中。卸载时先停止任务，备份手改内容，将对应技能移出宿主扫描目录。确认没有其他任务使用该解释器后，仅清理本次独立环境。保留笔记、队列及其他环境。

## 在临时库检索 NAT

在新目录开始。已有克隆时直接进入仓库根目录，跳过前两行。在 Linux 上准备 Git、Python 3.10+ 和 venv。以下示例只用核心依赖，在临时目录建库，无需视频、模型、GPU 或 Obsidian。

```bash
git clone https://github.com/KDByyh/video-notes.git
cd video-notes
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements-core.txt

LIB="$(mktemp -d)/library"
python3 scripts/library.py --library "$LIB" init
for title in 计算机网络速通 公网访问与内网穿透; do
  cp "examples/home-network/$title.md" "$LIB/Videos/$title-视频总结.md"
done
python3 scripts/library.py --library "$LIB" index
python3 scripts/library.py --library "$LIB" search NAT --per-note
```

搜索结果应同时命中《计算机网络速通》和《公网访问与内网穿透》。上面的命令只复制两篇笔记用于检索。要沿着卡片链接阅读，请打开完整的 [示例目录](../examples/home-network/开始阅读.md)。

## 从源码构建离线包

提交前可在仓库根目录运行 `bash tools/check-release.sh`，复验源码和临时安装版。另存离线包时使用以下命令。解压外层 ZIP 后按 [安装说明](../INSTALL.md) 校验并安装。

```bash
set -eu
OUT=$(mktemp -d)
python3 release.py build "$OUT/video-notes-4.0.0rc4.dev1.zip"
python3 release.py audit "$OUT/video-notes-4.0.0rc4.dev1.zip"
echo "$OUT"
```

## 依赖与环境

以下仓库命令从项目根目录运行，使用 Python 3.10+。从其他工作区操作请按[环境初始化](../SKILL.md#从当前工作区执行)使用技能绝对路径。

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

按[GPU 转写步骤](../INSTALL.md#可选-gpu-转写)配置独立环境。Linux 需确保运行库可被动态加载器找到，Windows 才执行 DLL 预检。以完成行的 dev 和诊断文件里的 device 为准。普通模式可回退，缺少可用设备时可指定 --device cpu。

> 模型下载：脚本默认把 `HF_ENDPOINT` 指向 `hf-mirror.com`（国内直连 huggingface 常超时）。
> `--model auto` 会**优先使用本地已缓存的模型**（medium > small > base > tiny），缓存缺位才下载。

---

## 手动执行

在独立 Bash 会话把 SKILL 设为技能根目录的绝对路径，执行[入口初始化](../SKILL.md#从当前工作区执行)。依次按[单篇制作](../references/production.md)中的准备、计划、文字依据、暂存和发布步骤操作。按实际素材选[字幕或转写](../references/speech.md)，默认不保存私人转写存档。

转写脚本常用参数如下。

| 参数 | 作用 |
| --- | --- |
| `--model auto` | 默认。优先用缓存里最大的模型 |
| `--model medium` | 指定 medium，按素材评估准确率和耗时 |
| `--device cpu` | 强制 CPU，显卡被别的任务占着时用 |
| `--window 25` | 合并稿每行覆盖的秒数；口播密可以调 30，快节奏演示调 15 |
| `--start/--end` | 只转指定区间 |
| `--initial-prompt "……"` | 术语前导，源头减少谐音错字；一行、只放专名、≤60 字 |
| `--domain 数学` | 只套用术语表里匹配的节（「通用」始终套用），避免跨学科误替换 |
| `--glossary FILE` | 换一份术语表 |

参见[各阶段退出状态与恢复](../references/production.md#失败恢复)。不同命令的退出码含义不同。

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

### 来源标识与旧稿预览

发布时自动写入 YAML 文件头，不需要建库。可在暂存稿里填写 title、domain，以及文本列表 topics、concepts、prerequisites、tags。未测阅读时间保留 null。文件头仅放可公开的信息，未知字段会保留，注释和排版可能变化。使用 PyYAML 安全读取，拒绝重复键、别名、未闭合或超过 65536 字符的文件头。旧稿和未知版本均不自动改写。

```bash
python3 scripts/metadata.py "库/课程/index.md" --library "库"
# 仅在人工核实来源后执行。示例 BV 和分集需换成实际值
python3 scripts/metadata.py "库/课程/index.md" --library "库" --confirm-source bilibili:BV1234567890:p2
```

不加确认参数只读。可省略 --library 单独检查 index.md 或 *-视频总结.md。JSON 中 ok 表示两个标识齐全，pending 表示待确认，unsupported 表示未知版本。记录冲突退出 1。确认仅新增库内 .video-notes/mappings/ 文件，保留原稿。支持 bilibili:BV号:p分集、youtube:视频ID、local:完整SHA256。相同标题不会自动合并。不要用私人路径代替本地摘要。

用 [补图与修订流程](../references/quality.md#图片路径与补图) 另建版本，纯文字同样支持。已有映射时给 refetch.sh 加 --library "库"。修订仍需原来源记录。

### 可选本地知识库

```bash
python3 scripts/library.py --library "知识库" init
# 将选定的单篇目录副本放到 知识库/Videos/ 下
python3 scripts/library.py --library "知识库" --json scan --dry-run
python3 scripts/library.py --library "知识库" index
python3 scripts/library.py --library "知识库" search "合并数据"
```

使用 Python 标准库 SQLite。按[知识库指南](../references/library.md)映射现有目录、查重、查看章节和重建。给组装脚本显式传 --library 才在发布后更新索引。

要查某个操作出自哪一节，先用 `search "连接" --per-note --limit 3`，再用 `followup NOTE_ID --chapter 1` 核对。详见[单篇分段追问](../references/followup.md)，包含私有转写、来源失效和证据冲突的处理。

按[跨片比较与路线指南](../references/synthesis.md)用 compare 核对多篇结论的出处。运行 `python3 scripts/library.py --library "知识库" route` 预览收藏的学习顺序、已读课程与前置缺口。

按照[通用 Markdown 导航](../references/library.md#通用-markdown-导航)确认领域、专题及概念别名。更新索引后，运行 `python3 scripts/library.py --library "知识库" navigate --dry-run` 预览，确认后改用 `--apply`。打开 `知识库/Navigation/index.md` 即可离线浏览。旧版索引首次运行 index 时自动重建。

按 [Obsidian 中文指南](../references/obsidian.md)试读[两篇原创练习](../examples/obsidian/Vault)，或用 obsidian 子命令预览导出到新库或已有库的指定子目录。

用 `python3 scripts/library.py --library "知识库" progress NOTE_ID` 查看单篇阅读状态，明确要更改时带上刚读取的 `--if-match` 指纹和 `--status reading --favorite` 标为在读并收藏。用 `python3 scripts/library.py --library "知识库" stats` 查看各状态、领域和最近阅读。详见[学习记录与统计](../references/library.md#学习记录与统计)。私人记录保存在 Learning，迁移时请一并备份。

先运行文件自检，再核对正文、逐图证据和原目标。

```bash
python3 scripts/check-notes.py "视频总结/<短名>/<标题>-视频总结.md" --work "<素材目录>"
# PASS / FAIL + 量化数字；退出码 1 表示有硬伤
```

---

## 投递队列（可选，跨工作区）

浏览器按钮只投递链接。切换工作区后，指定要处理的条目，笔记默认发布到该工作区的 `视频总结/`。

队列默认目录为用户主目录下的 `.dsh/video-notes-hook/`。数据目录可用环境变量 VIDEO_NOTES_QUEUE_DIR 覆盖。命令行用 `python3 scripts/queue.py list --json` 查看待办。指定 ID 处理、回写与中断恢复见[队列指南](../references/queue.md)。

RC3 默认关闭浏览器投递，安装不会启动服务，详见[已知限制](releases/RC3-LIMITS.md)。服务不会自动注册计划任务。已有测试环境如需手动验证，可在隔离目录运行以下命令。只在该前台窗口按 Ctrl+C 停止。

```bash
VIDEO_NOTES_QUEUE_DIR="$(mktemp -d)" python3 webhook/hook_server.py
```

显式启动时生成或复用本地 token.txt。浏览器脚本保留 `__TOKEN__` 占位符时不创建按钮。私人配置和令牌不要提交。健康接口仅返回存活状态。来源、投递令牌及升级注意事项见[安装说明](../INSTALL.md)。

---

## 制作约束

按[抽帧预设](../references/presets.md)执行，录屏默认 1920 宽，数学和代码强制 stable，长视频不用 scene。模型读图累计拼图 ≤3、单帧 ≤6、裁切 ≤4、合计 ≤9 次，重看也计入。发布后核对文件、内容及原目标，再决定是否结单。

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

- **全量套用**（默认）：所有节都生效。
- **按领域套用**：`--domain 数学` 只取「通用」节 + 标题含「数学」的节。数学课不会被 Git 的词表误伤，换学科也不用重写整表。

再加 `--initial-prompt "考研线性代数：伴随矩阵 特征值 秩"`，把术语提前到 ASR 之前——这是全案里唯一零时间成本的准确率提升。

转写和合并脚本都会自动套用，长词优先（英文按词边界匹配，避免 `Gate` 吃掉 `Gate Hub`）。确认需维护词表时再写入系统性错词。**画面里出现的字永远优先于替换表。**

## 验证与排错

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
