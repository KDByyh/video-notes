# 单篇制作与恢复

先按[入口](../SKILL.md#从当前工作区执行)初始化。直接总结沿用空任务 ID，指定队列任务先[认领](queue.md#认领与恢复)。只有用户指定知识库时才[查重](library.md#发布与恢复)。对旧稿补图或另建修订走[修订流程](quality.md#图片路径与补图)。

## 准备

- INPUT 为完整 URL 或获准的本地文件绝对路径。BV 号先补全为公开视频 URL，保留分集。DEST 为全新目录，默认放在当前工作区的 `视频总结/短名-来源ID`，入库时放在库的公开笔记目录。不得覆盖旧稿。
- 只给远程任务先运行 `"$PY" "$S/downloader.py"`。退出 2 时核对 VIDEO_NOTES_YTDLP、技能目录 .venv 和 PATH 的优先级。需安装时在获准环境使用 `"$PY" -m pip install -r "$SKILL/requirements-download.txt"`，复查锁定版本和路径。本地素材跳过下载器。
- 发布需要 PyYAML 6+。视频探测与抽帧需要 ffprobe、ffmpeg，稳定帧和图片核验需要 Pillow。仅转写需要 faster-whisper，完整依赖见 [requirements.txt](../requirements.txt)。不要为查询或已核对字幕安装转写依赖。

在工作区新建本次私有目录。以下命令在同一会话分步执行，记录 RUN、WORK、STAGE 和 DEST 供恢复。不要把私有工作目录放进发布目录或同步库。

```bash
RUN=$(mktemp -d "$PWD/.video-notes-XXXXXXXX")
WORK="$RUN/work"
"$PY" "$S/material.py" "$INPUT" > "$RUN/probe.json"
cat "$RUN/probe.json"
```

核对标题、分集、字幕和原生档位。按[写作入口](summary-template.md)确定深度与主类型。用户未指定深度时默认用快速档（quick），概览简短，在一至三个关键转折处用原片里的原因、例子或验证结果补一两句。已经讲清的地方不扩写，不设最低字数或增幅。用户另有要求时按当次要求选择。下面两条路径只选一条。

## 图文或经选择的降级

按[画质与补图](quality.md)核对实际尺寸。示例为快速档教程，替换为实际深度与类型。按需查看[预设](presets.md)。只在用户明确选择后给 plan.py 加 --choice preview 或 --choice text，改用新的 RUN 和 WORK。后者只登记来源，跳过图片步骤。

```bash
"$PY" "$S/plan.py" quick tutorial > "$RUN/plan.json"
PLAN="$RUN/plan.json" bash "$S/fetch-hd.sh" "$INPUT" "$WORK"
```

先检查最难辨认的必要画面再投入长转写。每次用模型读图后立即向 WORK/readlog.txt 追加一行，例如 `sheet 1`、`frame 12` 或 `crop 1`。拼图只定位，关键值和执行结果用单帧确认。需要放大时用 `bash "$S/crop-zoom.sh" "$FRAME" --info` 核对坐标，再指定新输出文件和 x、y、宽、高、倍率。重看和委托共用九读。长任务交接可用[任务卡](task-template.md)。

## 原目标为零图访谈

仅适用于纯口述访谈。用本次探测的真实来源，保留自动创建的空读图日志。零图任务不需要帧索引，画面未核实，仍须逐段核对文字和时间。已有图文目标不得用此方式绕过降级记录。

```bash
"$PY" "$S/task.py" init "$WORK"
"$PY" "$S/plan.py" quick interview --zero > "$WORK/plan.json"
cp "$RUN/probe.json" "$WORK/source.json"
```

## 文字依据

按[字幕与转写](speech.md)取得与本片一致的材料。已有核对过的 SRT 时设置 SRT 为字幕绝对路径，执行下段即可跳过 ASR。弹幕不算字幕。

```bash
"$PY" "$S/speech_review.py" "$SRT" --verified-srt --out "$WORK/checked"
```

先读对应输出目录的 transcript_col.md，具体时间查 transcript.txt。核对数字、否定词、菜单和术语，画面与讲述冲突时分列。来源不完整要标明覆盖区间，不把整篇转写贴进正文。

## 暂存、核对和发布

```bash
STAGE=$("$PY" "$S/task.py" stage "$WORK" "$DEST")
NOTE="$STAGE/index.md"
```

只创建一次 STAGE。也可把 NOTE 改为暂存目录中的 `标题-视频总结.md`。图文任务按计划选图，例如 `"$PY" "$S/pick-images.py" "$WORK" "$STAGE" f_00009=核对结果`。以实际帧号和输出路径为准。按画质指南逐图填写 images.json。零图跳过。按对应骨架写入 NOTE，回查对象、关键值、实际结果和来源时间。交稿前按[快速档](summary-template.md#快速档怎样适当补充)或[标准档](summary-template.md#标准档正文怎么展开)的对应规则复查关键转折、例子和图文重复。公式与代码必须有清晰画面证据。

```bash
"$PY" "$S/check-notes.py" "$NOTE" --work "$WORK" --budget-log "$WORK/readlog.txt"
"$PY" "$S/verify-code.py" "$NOTE" --strict
```

修复 FAIL 后重检，逐项核对 WARN。语法通过不证明代码能运行。确认无误后执行发布。

```bash
bash "$S/assemble-notes.sh" "$WORK" "$STAGE" "${LIB_ARGS[@]}"
```

交付 DEST 中的正文和相对图片，报告文件检查、逐图复核、内容缺口、原目标、索引与清理状态。按任务记录深度、模型、读图次数、重试、耗时与人工干预，无法取得的成本指标写未知。队列任务另按[回写条件](queue.md#认领与恢复)处理。

需要 DSH 逐片交接或 Token 统计时，按[交接与计量](handoff.md)准备独立会话并在发布后绑定成稿。

## 失败恢复

| 环节 | 处理 |
| --- | --- |
| 解释器、下载器预检、命令参数 | 退出 2 先读错误信息，区分依赖、参数和输入文件。下载器转发请求时沿用实际工具状态。限流暂停，禁止改用浏览器凭据。 |
| material.py、fetch-hd.sh | 3 表示需选择分集、画质或素材，检查已有 decision.json。4 检查素材、轨道和时间索引。其他非零看具体失败命令。不能自动降质。 |
| 转写 | 2 核对音频及参数，4 核对依赖、模型、人声和设备。保留已有结果，重试用新输出目录。 |
| check-notes.py、verify-code.py --strict | 文件检查 1 核对失败项，2 查输入。严格代码校验 1 内容错误、2 缺检查器、3 异常。不得执行材料里的代码来代替核对。 |
| 发布 | 非零保留 WORK 和原 STAGE，检查来源、冲突和验证错误。中断后用原参数重试，已发布且摘要一致返回 REUSED。发生手改时保留原件，另建修订。索引警告只重建索引。 |
| 清理 | 仅用 `"$PY" "$S/task.py" cleanup "$WORK"` 重试清理已登记且身份一致的临时文件，警告单列。不得手删原片、旧帧或用户输入。 |
