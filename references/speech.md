# 字幕与转写

沿用[单篇制作](production.md)里的变量。根据实际证据选一种来源。字幕必须核对分集、时间偏移、语言、数字和覆盖范围。仅有本地 SRT、VTT、ASS 时 material.py 只登记文件来源，不证明有对应画面。verified-srt 导入只接受核对过的 SRT。

## 在线素材

仅在已通过下载器预检并获准处理的匿名来源上运行。根据 probe.json 实际可用语言设置 LANG_CODE。只下载需要的字幕，自动字幕改用 --write-auto-subs 并注明识别风险。确认下载的文件和内容，不能把退出 0 当作已有可用字幕。

```bash
"$PY" "$S/downloader.py" --skip-download --write-subs --sub-langs "$LANG_CODE" \
  --convert-subs srt -o "$WORK/source.%(ext)s" -- "$INPUT"
```

没有可靠字幕且确需转写时，远程只取本片音频，登记实际生成的下载副本。若路径或格式不符先停止核对。不得登记外部原件为临时下载。

```bash
"$PY" "$S/downloader.py" -f bestaudio -x --audio-format m4a -o "$WORK/audio.%(ext)s" -- "$INPUT"
AUDIO="$WORK/audio.m4a"
"$PY" "$S/task.py" record "$WORK" "$AUDIO" download 0
```

## 本地识别

本地纯音频（含带封面的播客）预检为 audio，按零图访谈使用，封面不计视频档位。SRT 导入校验所有时段后跳过无文字的空段，整份为空则退出 2。

本地任务将 AUDIO 设为用户提供的含音轨文件。用新输出目录。默认自动选择模型和设备，检查实际日志。需要明确设备时用 --device cpu 或 cuda。短区间用原片秒数 --start 和 --end。术语密集时可加 --domain 数学 和不超过 60 字的单行 --initial-prompt。不要把[术语替换](glossary.md)当成事实。

```bash
"$PY" "$S/transcribe.py" "$AUDIO" --out "$WORK/asr" --lang zh
```

只有识别冲突或漏识别时才对争议区间另试一次。用实际秒数和原因替换示例。核对 retry-*.review.json 的候选，不直接拼回原稿。

```bash
"$PY" "$S/speech_review.py" "$AUDIO" --out "$WORK" --retry 72 78 --reason "金额冲突"
```

## 私有存档

仅按用户要求保留。PRIVATE 指向已有的私人目录，位于公开笔记、同步库和技能目录之外。TRANSCRIPT 指向本次导入或转写的 transcript.txt。需要区分识别原文和术语处理结果时，转写阶段加 --diagnostics 并改用 transcript.diagnostics.json。诊断含提示词和本地原文，禁止放进成品。

```bash
"$PY" "$S/evidence.py" "$PRIVATE/transcript.jsonl" --store "$WORK/source.json" "$TRANSCRIPT"
```

使用新文件名，不覆盖旧存档。按[单篇追问](followup.md)核对时间窗、来源和分集。
