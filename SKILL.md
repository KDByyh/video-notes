---
name: video-notes
description: 把视频链接（B 站或 yt-dlp 支持的站点）转成带高清关键截图的 Markdown 总结，并按清单清理临时文件。用于「总结这个视频」「视频要点」「这条视频讲了什么」「看看这个 BV 号」「视频笔记」「视频转文字总结」等请求；用户只丢链接、或要求把视频变成文档时也要用它。
whenToUse: 用户给出视频链接/BV 号并想要文字总结、要点、时间轴或笔记；或要求把视频内容落成 md 文件。
---

# 视频转笔记

远程素材先执行 `python3 <skill>/scripts/downloader.py`，核对锁定版本及实际路径。退出 2 时在对应环境安装 `python3 -m pip install -r <skill>/requirements-download.txt`。本地输入跳过。

先看[素材预检与画质验收](references/quality.md)。优先核对最难辨认的画面，再投入全片转写。教程的文件检查通过后仍须核对原生档位和逐图证据。仅文字降级用 `--choice text`，不要求图片。

产出物是一份能直接读的 Markdown + 若干张看得清的关键截图，仅按登记清理临时文件。

> 与别人的 `video-note` skill 共存时：本 skill 只做「总结 / 要点 / 时间轴 / 视频转文字」，
> 不产出逐段全覆盖的长笔记；需要那种请用 `video-note`。

## 硬性契约

| 项 | 规则 |
| --- | --- |
| 产物目录 | `视频总结/<短名>-<BV或ID>/` |
| 图片 | `images/NN-HH-MM-SS-内容.jpg`（序号-时-分-秒-slug），按 WORK/plan.json 配图，用 `pick-images.py` 生成，正文用相对路径引用 |
| 正文 | `<标题>-视频总结.md` 或 `index.md`，按对应类型模板写 |
| 图注 | `*06:48 内容（1080P）*`——时间 + 内容 + 画质来源，四段齐才算合规 |
| 抽帧宽度 | 默认 **1920**，文件下限 1280。按源高度标注，关键文字逐图核实 |
| 清理 | 仅 python3 scripts/task.py cleanup WORK 按清单处理。禁止自行删除音视频或旧帧。 |
| 自检 | 收尾跑 `check-notes.py`，**PASS 才算写完** |
| 读图预算 | 拼图 ≤3 张 + 单帧 ≤6 张 + 裁切 ≤4 张，**总读图不超过 9 次** |

## 队列模式（跨工作区）

用户说「处理队列」「队列里还有几条」「把投递的那些都做了」时走这条路。**队列是全局的，跟当前工作区无关**——换到任何目录都能读：

```
%USERPROFILE%\.dsh\video-notes-hook\queue.jsonl
```

```bash
python <skill>/scripts/queue.py list            # 只看 pending（默认）
python <skill>/scripts/queue.py list --all      # 全部历史
python <skill>/scripts/queue.py add "URL" --title "标题"   # 没有浏览器按钮时手动入队
VIDEO_NOTES_TASK_ID=$(python3 <skill>/scripts/queue.py claim 15) || exit 1
export VIDEO_NOTES_TASK_ID  # 仅当前任务，创建 WORK 前设置
# 完成发布或确认失败后，二选一
python3 <skill>/scripts/queue.py done "$VIDEO_NOTES_TASK_ID" --out "视频总结/xxx"
# python3 <skill>/scripts/queue.py fail "$VIDEO_NOTES_TASK_ID" --note "缺 yt-dlp"
unset VIDEO_NOTES_TASK_ID
python <skill>/scripts/queue.py rm --match 关键词 --dry-run   # 先看要删哪些
python <skill>/scripts/queue.py rm --match 关键词             # 批量删（自动备份 queue.jsonl）
```

- 条目定位：纯数字按行号（1 起），否则按 `id`。
- 每条按本 skill 正常流程做完后 `done --out <产物目录>`；跑不动就 `fail --note`，别留 pending 挂着。
- 产物落在**当前工作区**的 `视频总结/<短名>-<BV或ID>/`——队列在全局，产物在本地，这是故意的。
- 服务端只有一处：`webhook/hook_server.py`（`pythonw` 常驻，计划任务 `dsh-hook-server` 保活），`curl 127.0.0.1:8765/health` 能看到队列路径与条数。
- 数据目录可用环境变量 `VIDEO_NOTES_QUEUE_DIR` 覆盖（自测、开第二条队列时用）。

## 流程

### 0. 判路线

用户明确指定有权处理的本地原片或平台允许用于抽帧的导出文件时，直接使用本地路径，跳过在线探测。先运行 `python3 <skill>/scripts/material.py "$VIDEO"` 核对源尺寸和时长，再把同一路径作为 fetch-hd.sh 的第一个参数。核对视频与分集，保留原文件。

在线高清入口仅匿名使用。未确认平台允许本任务的账号接口前，不读取浏览器凭据，不要求用户发送 Cookie。播放器可选档位和导出图片宽度均不能证明取得了高清源流。

在线任务先 `video_material action=probe` 拿标题/时长，并看 hint 判断有无站方字幕：

- **有字幕** → `video_material action=material`（或 `python3 <skill>/scripts/downloader.py --write-subs --write-auto-subs --sub-langs "zh-CN,ai-zh"`），转写这步接近零成本。
- **无字幕** → `scripts/transcribe.py`，GPU 优先，自动降级。
- **要认画面里的字**（软件演示、报告、参数表）→ `scripts/fetch-hd.sh`，因为插件抽帧固定 640 宽。
- 先用 fetch-hd.sh 创建全新 WORK，再向 WORK 转写，输入放外部。仅转写用 python3 scripts/task.py init WORK。

**再判类型**，选对应模板（选错类型是这类笔记最常见的失败模式）：

| 类型 | 判断特征 | 模板 | 抽帧 |
| --- | --- | --- | --- |
| 教学 / how-to | 有操作步骤、软件界面、命令 | `summary-template-tutorial.md` | `interval` |
| 科普 / explainer | 讲机制、讲原理、给数据 | `summary-template-explainer.md` | `interval` |
| 观点 / 评论 | 有明确主张，靠论证说服你 | `summary-template-opinion.md` | `interval` |
| 访谈 / 播客 | 多人在说话，观点分散 | `summary-template-interview.md` | `interval` |
| 数学 / 代码 | 有公式推导、代码逐行演示 | `summary-template-mathcode.md` | **`stable`** |

混合型按「主体 70%」归类，次要部分用该模板的附加小节承接，别把两套骨架硬拼。

### 1. 音频与转写

```bash
python <skill>/scripts/transcribe.py INPUT.m4a --out WORK --lang zh
```

- `--model auto`（默认）优先用 **本地缓存里最大的模型**（medium > small > base > tiny），缓存缺位才下载；要强上某档就 `--model medium`。
- device 自动选择：`cuda/float16` → `cuda/int8_float16` → `cpu/int8`，任一步失败自动降级，不会半途而废。
- 启动先做 cublas 预检：缺 pip 版 CUDA 运行库时**直接走 CPU**（`int8_float16` 在缺库时会静默挂死，不能靠 try/catch 兜）。
- 实测 110 分钟音频：GPU 20.8× 实时 ≈ 5~6 分钟，纯 CPU 7.4× ≈ 15 分钟。
- 产出三份：`transcript.txt`（逐句）、`transcript_col.md`（每 25 秒合并，**优先读这份**）、`transcript.srt`。
- 转写与合并都会自动套用 `references/glossary.md` 的术语替换。
- 音频来源：`python3 <skill>/scripts/downloader.py -f bestaudio -x --audio-format m4a`，别整段下载视频再抽音轨。
- 只想核对某一段：`--start 720 --end 1080`。
- **术语密集的视频先给前导提示**（零时间成本，源头减少谐音错字）：

  ```bash
  python <skill>/scripts/transcribe.py INPUT.m4a --out WORK --lang zh \
    --domain 数学 --initial-prompt "考研线性代数：伴随矩阵 特征值 秩"
  ```

  约定：`--initial-prompt` 一行、只放专名、**≤60 字**（超了会带偏断句）。
- `--domain 数学` 只套用「通用」节 + 标题含「数学」的节；省略则全量套用（老行为）。

### 2. 高清帧

```bash
bash <skill>/scripts/fetch-hd.sh "URL" WORK auto 1920 interval
```

- `EVERY=auto` 时脚本按全片分段，在各段中点附近选择解码原帧，**一次就铺满全片**。
- 档位见 `references/presets.md`：口播 talk / 录屏 screen / 板书 board。
- 脚本自检分辨率、抽帧、拼 4×4 图、生成两份索引，按登记清理下载副本，KEEP_VIDEO=1 可保留。
- **长视频（>40 分钟）或空镜多**：用 `interval`。`scene` 在 `-frames:v` 上按时间顺序截断，只覆盖前段；打满 MAXF 时脚本会告警。
- **数学/代码**：`MODE=stable`，`MAXF=120~160`，`SETTLE=3`。

  ```bash
  MAXF=150 SETTLE=3 bash <skill>/scripts/fetch-hd.sh "URL" WORK auto 1920 stable
  ```

  `stable` 用 scene 检测找版面变化，再往后 `SETTLE` 秒取帧，最后比对相邻两帧像素差确认「已定格」——拿到的是已经写完的版面，不是推导写到一半的中间态。

  | 症状 | 调法（本机实测值） |
  | --- | --- |
  | 候选点过少（板书渐变被判成同帧） | `SCENE_T=0.002 STABLE_DIFF=1.2` |
  | 候选点过多（光标/滚动条持续小改动） | `SETTLE=4`，`SCENE_T=0.012~0.02`；帧数靠拼图定位，不要逐帧读 |
  | 帧数打满但只覆盖前段 | 先看 `frames_index.txt` 末行时间；v2.1 起已修，若复现则把 `MAXF` 调到候选数 |

  实测参考：3B1B 那支 27:49 动画课 `SCENE_T=0.012 SETTLE=2 MAXF=140` → 候选 650、保留 130 帧、覆盖 0:00–26:55。
- **公式/小字认不清**：先看四块坐标，再裁切放大。

  ```bash
  bash <skill>/scripts/crop-zoom.sh frames/f_00012.jpg --info
  bash <skill>/scripts/crop-zoom.sh frames/f_00012.jpg crop.png 120 380 780 300 3
  ```

### 3. 读（两遍法）

1. 读 `transcript_col.md` 合并稿（行数比逐句稿少一个数量级），必要时回查 `transcript.txt` 的具体时间点。
2. 读 `sheets/` 拼图定位结构（每张 16 格）。**拼图只用来定位，不用来抄字**。
3. 只对要写进总结的数字、型号、报告结论，回读对应的 `frames/f_*.jpg` 单帧。
4. 挑图技巧：把候选帧拼成一张 4×4 的"候选印相纸"，一次读图确认全部候选，避免逐张试读。

### 4. 写正文

按类型选模板（`references/summary-template.md` 是总入口）：结论先行 → 主线 → 时间轴 → 数字（标出处）→ 存疑。

**数学/代码额外一步**：把誊写出的代码块和 LaTeX 块过一遍校验，`能编译`是唯一客观门槛。

```bash
python <skill>/scripts/verify-code.py NOTES.md            # 全部块
python <skill>/scripts/verify-code.py NOTES.md --lang latex
```

FAIL 的块要么修，要么在正文里标红说明未验证——不要沉默通过。

### 5. 选图 → 落盘 → 自检

先运行 `STAGE=$(python3 scripts/task.py stage WORK DEST)`。下文 STAGE 指返回路径，只在该目录写 index.md 或 <标题>-视频总结.md。
**先按时间点选图**（文件名自带时间戳，缺图才能补）：

```bash
python <skill>/scripts/pick-images.py WORK STAGE \
  f_00009=融资结构图 f_00016=能力竞速
# 输出 images/01-00-06-48-融资结构图.jpg …
```

**最后跑自检，PASS 才算写完**：

```bash
python <skill>/scripts/check-notes.py "STAGE/<标题>-视频总结.md" --work "WORK"
# 图片缺失/宽度不足/数量越界/图注格式/时间轴错位 → FAIL，退出码 1
```

- 有 FAIL 就修，别解释。
- WARN 逐条判断：旧命名（老产物）、图注时间不在索引（多半是四舍五入，回查 `frames_index.txt` 的第三列秒数）都属于要处理的信号。
- 缺图不用重跑全片：`bash <skill>/scripts/refetch.sh WORK STAGE "STAGE/<标题>-视频总结.md"` 按文件名里的时间戳从原视频补回来。
- 数学/代码类额外跑 `verify-code.py`，失败块已修或标红。

### 6. 读图预算（可观测，不是口号）

每读完一次图，往 `WORK/readlog.txt` 追加一行：`sheet 1` / `frame 12` / `crop 1`。收尾交给自检器统计：

```bash
python <skill>/scripts/check-notes.py "STAGE/<标题>-视频总结.md" --work WORK --budget-log WORK/readlog.txt
```

超预算（拼图 >3 / 单帧 >6 / 裁切 >4 / 合计 >9）会给 WARN，说明你在逐帧试错，回去用拼图定位。

### 7. 长视频可派子代理（可选）

>60 分钟、帧多、图多时，把 `references/task-template.md` 填成 `WORK/task.md` 再派出去，主上下文只留路径。
派发话术只有一句：「先读 `WORK/task.md`，按它执行。」——别复述、别补充。
没有子代理能力就原地自己做，行为一致；**不要为了隔离而牺牲类型判断**（那需要全局上下文）。

## 档位

| 档 | 行为 | 用时 |
| --- | --- | --- |
| quick | 合并稿 + 章节骨架 + 5 张图 | 5~8 分钟 |
| standard | 上面这套（14 张图、精读关键段） | 10~15 分钟 |
| deep | 全段精读 + 逐命令核对 + 20 张图 | 25~35 分钟 |
| math-code | `stable` 抽帧 + 裁切放大 + LaTeX/代码校验 | 20~40 分钟（帧多、要回读） |

## 不要做

- 不要在 640 宽的帧上抄小字——认不清就补一张 1920 帧，不要猜。
- 不要逐张读几十张单帧：先拼图定位，读图预算是硬约束。
- 不要把语音识别的专有名词直接写进正文；先过术语表，再用画面核对。
- 不要留下 mp4/m4a，也不要把整段转写原文贴进 md。
- 不要在没有画面证据时补写作者没说过的论证。
- 不要从语音转写里抄公式或代码——口语没有结构信息，必错且错得没痕迹。
- 不要在 interval 抽帧的中间态上抄板书：数学类先用 `MODE=stable`。

## 失败分支

**退出码约定**：`0` 正常 / `2` 依赖缺失（装依赖后重跑）/ `3` **需用户决策，停下来把话术原样转给用户，禁止自行降质** / `4` 素材不足（说明后问要不要硬做）。
**只有 3 允许停下来问用户**，其余情况自行降级并把 WARN 记进正文。

| 退出码 | 现象 | 处理 |
| --- | --- | --- |
| 2 | 缺 yt-dlp / ffmpeg / python | 把安装命令原样告诉用户，不要硬跑 |
| 2 | 音频文件不存在 | 先确认 `INPUT.m4a` 真的下下来了 |
| 3 | 低于计划画质 | 保留待选择状态，询问本地高清、文字、本次预览或暂停 |
| 4 | 读不到视频流 / 时长 <3s | 素材异常，先确认下载的是正片 |
| 4 | 转写所有模型与设备组合都失败 | 检查音频有无人声、模型是否可用 |
| 0 | B 站 567 限流 | 暂停在线请求，待限流解除后再试 |
| 0 | 站方无字幕且音频很长 | 用 `transcribe.py` 走 GPU；无卡时 `--model small` 折中，或只转关键段 |
| 0 | GPU 不可用 | 脚本自动降级 CPU；要开 GPU 执行 `pip install -r requirements-cuda.txt`（自动挂 DLL，不用装 CUDA Toolkit） |
| 0 | 报 `cublas64_12.dll is not found` | 同上；或显卡驱动过旧，先更新驱动 |
| 0 | 模型下载卡住 | 确认 `HF_ENDPOINT` 指向镜像（脚本默认 `hf-mirror.com`） |
| 0 | 视频超 40 分钟 | 用 `MODE=interval`，`EVERY=auto` 会自动铺满；`scene` 会截断 |
| 0 | 画面大量空镜/转场 | 场景检测被转场吃满配额，改 `interval` 均匀采样 |
| 0 | 多 P / 合集 | 用完整 `?p=` 参数，确认下载的是目标分 P |
| 直播回放 / 无法下载 | 只做 probe 说明情况，不编造内容 |
| `stable` 模式候选点过少 | 板书是渐变、`mpdecimate` 认为是同一帧；调低 `MPHI=512 MPLO=200`，或缩 `SETTLE` |
| `stable` 模式候选点过多 | 提高 `SETTLE`，或把 `MAXF` 提到候选数的一半；帧多靠拼图定位 |
| 公式被字幕遮挡 | 裁切掉底部 12~15% 再读；或选字幕未换行的帧（相邻帧对比） |
| 代码块 `verify-code.py` FAIL | 回原帧重抄；故意不修就在正文标注「未通过校验」 |

## 资源

| 文件 | 用途 |
| --- | --- |
| `scripts/fetch-hd.sh` | 下载 + 抽帧（`interval`/`scene`/`stable`）+ 真实时间戳索引 + `source.json`，按登记清理下载副本 |
| `scripts/extract-stable.py` | 稳定帧提取：scene 找版面变化 → 延迟定格 → 相邻帧对比确认已静止 |
| `scripts/pick-images.py` | 按帧号选图并生成 `NN-HH-MM-SS-slug.jpg` |
| `scripts/check-notes.py` | 成品自检：图片/图注/时间轴/清理/出处，输出 PASS/FAIL 与量化数字 |
| `scripts/refetch.sh` | 按图片名里的时间戳从原视频补回缺失或低清的图 |
| `scripts/crop-zoom.sh` | 裁公式/代码区域并放大；`--info` 给四块坐标，`--quadrants` 切四块 |
| `scripts/verify-code.py` | 校验 md 里的代码/LaTeX 块（python/bash/json/js/latex） |
| `scripts/transcribe.py` | GPU 自适应转写 + 自动挂 CUDA DLL + 术语表 + 合并稿 + SRT |
| `scripts/merge-transcript.py` | 已有转写稿的后处理：按窗口合并 + 术语替换 |
| `scripts/assemble-notes.sh` | 建产物目录、搬索引、清理、校验图片引用 |
| `scripts/queue.py` | 全局投递队列的读/写（`path`/`list`/`add`/`done`/`fail`），换工作区照样能用 |
| `webhook/hook_server.py` | 本机 127.0.0.1:8765 接 B 站按钮投递；数据写到全局队列目录 |
| `webhook/bili-notes.user.js` | 篡改猴脚本模板（`__TOKEN__` 用数据目录 `token.txt` 替换后安装） |
| `webhook/start-hook.bat` | 手动起服务（正常情况下计划任务已经保活） |
| `references/glossary.md` | ASR 系统性错词替换表 |
| `references/presets.md` | talk / screen / board 三档参数 |
| `references/summary-template.md` | 类型总入口 + 共用硬规则 + 自检清单 |
| `references/summary-template-{tutorial,explainer,opinion,interview,mathcode}.md` | 五类正文骨架 |
| `references/task-template.md` | 长视频派子代理用的任务卡（可选） |
| `scripts/selftest.sh` | 30 秒自证：校验器能不能抓到坏产物 |
| `requirements.txt` / `requirements-cuda.txt` | 基础依赖 / GPU 运行库 |
| `README.md` | 对外介绍与安装使用说明 |
| `AGENTS.md` | 维护约定：每次改动必须提交推送 |

### 任务计划
在新路径运行 `python3 scripts/plan.py quick tutorial > task-plan.json`，再用 `PLAN=task-plan.json bash scripts/fetch-hd.sh URL WORK`。写作先读 WORK/plan.json，校验传 --work WORK。quick 目标 5（1～5）、standard 目标 14（10～15）、deep 目标 20（1～20），少于目标在 images.reason 记录证据不足原因。纯访谈用 interview --zero。每次读图追加 WORK/readlog.txt，拼图 3、单帧 6、裁切 4、合计 9 次封顶。math-code 强制 stable。无计划时沿用旧参数。

### 发布与恢复
检查完运行 `bash scripts/assemble-notes.sh WORK "$STAGE"`。脚本要求 WORK/source.json 含公开 url，严格检查实际正文及代码，整目录无覆盖发布。只有 PUBLISHED 或 REUSED 后才用 queue.py done ID --out DEST。保留原 STAGE 路径供重试。手改或来源冲突时保留原目录，另开任务和修订目录。清理警告单独处理。

投递只入队。claim 按行号或 ID 将 pending 改为 processing，打印稳定 ID。恢复时用 list --all --json 找到原 ID，按 ID 回写。队列损坏时按报错行号修复，勿跳行重写。更新脚本后重启现有 webhook 进程以启用共享锁。

### 中文证据核对
优先使用经核对、时间与当前分集一致的字幕。用 `python3 scripts/speech_review.py checked.srt --verified-srt --out WORK/checked` 导入到新目录，跳过 ASR。弹幕不能充当字幕。否则用 transcribe.py，分段交叉核对数字、否定词、菜单和术语。仅在发现冲突或漏识别时用 `python3 scripts/speech_review.py INPUT.m4a --out WORK --retry 1805 1812 --reason "金额冲突"`。参数为原片秒数，按实际争议替换。每个区间只试一次。读取 retry-*.review.json 候选，禁止直接拼回原稿。没有画面或可靠语音支持时在笔记列出时间和存疑原因。

### 分层阅读实验
写作前标出章节、必要画面、核查问题。教程按概览、知识地图、核心步骤、时间轴和追问组织。优先核对影响结果的设置、冲突处和最终状态。低密度片段在时间轴保留位置。标清来源、AI 补充、推论和存疑，放大图片仍标源画质。总读图上限 9 次。仅在用户要求保留时用 evidence.py 将转写存到成品之外；按区间检索，不把全文带入笔记。对照时用 reading_trial.py 记录实测和未知项。
