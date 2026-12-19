# 任务卡模板（可选：把一条视频派给子代理时用）

**什么时候用**：视频 >60 分钟、帧多、需要核对多处画面，主上下文会被吃掉。这时把本模板填好存成 `WORK/task.md`，派发话术只有一句：

> 先读 `WORK/task.md`，按它执行。别复述，别补充。

**什么时候不用**：默认不用。单 agent 环境没有子代理能力时，原地按 SKILL.md 自己做即可，行为完全一致。

---

````markdown
# 任务卡

- 技能根目录为 {SKILL 绝对路径}。按该目录下 SKILL.md 的环境段初始化。沿用分配的 WORK、STAGE 和 NOTE 绝对路径，不认领、不发布。
- 视频：{标题} · {时长} · {BVID}
- 深度：{quick|standard|deep}
- 类型：{tutorial|explainer|opinion|interview|math-code}
- 按技能目录下的 references/summary-template.md 选择唯一骨架（math-code 对应 mathcode 文件）
- 转写：{实际字幕或转写输出目录}/transcript_col.md（**先读这份**）；要精查某句回同目录 transcript.txt 的 [起-止]
- 帧索引：{WORK}/frames_index.txt（f_00012.jpg → 00:06:48，第三列是精确秒数）
- 拼图：{WORK}/sheets/sheet_001.jpg …（**只用来定位，不抄字**）
- 源信息：{WORK}/source.json（url / 原始分辨率；补图靠它）
- 输出：{STAGE}/{短名}-视频总结.md，图片放 {STAGE}/images/

## 硬规则（照做，别发挥）
- 先读 {WORK}/plan.json，按 images 配图，少于目标在 images.reason 说明，不能突破范围。合计读图 ≤9。

- 图注格式：`*06:48 内容（1080P）*`，按源高度标注
- 图片命名：用 `pick-images.py` 生成 `NN-HH-MM-SS-slug.jpg`，不要手写名字
- 数字必须标出处：`（画面 06:48）` 或 `（讲述 12:10）`，两者不能混
- 语音与画面冲突 → 以画面为准；都对不上写「存疑」+ 时间点
- 没有证据不补写；存疑写时间、原因和受影响结论

## 读图预算（硬约束，超了先说）

| 类型 | 上限 | 记法 |
| --- | --- | --- |
| 拼图 | ≤3 张 | 每次读完往 `{WORK}/readlog.txt` 追加 `sheet 1` |
| 单帧 | ≤6 张 | 追加 `frame 12` |
| 裁切 | ≤4 张 | 追加 `crop 1` |

主任务与子任务共用预算和日志，重看计入。先复用已读观察，再按需拼图定位、单帧确认、裁切看小字。零图任务跳过图片步骤，保留空日志，注明实际文字依据。

## 交稿核对
按概览、知识地图、核心内容、时间轴、追问组织。对照入口逐项回查对象、关键值、执行后结果与来源时间。补入正文或图注，只保留有助理解、复现或排错的字段。区分原片、AI 补充与推论。

## 完事必跑

```bash
"$PY" "$S/check-notes.py" "$NOTE" --work "$WORK" \
  --budget-log "$WORK/readlog.txt"
# FAIL 修复后重检，逐条处理 WARN。分别回报文件结果、内容缺口和原目标状态
```

数学/代码类再加：

```bash
"$PY" "$S/verify-code.py" "$NOTE" --strict
```

## 禁止

- 改 `frames/`、`sheets/`、`source.json`
- 删素材、重新下载、联网
- 编造画面里没有的内容
- 把整段转写贴进正文
````
