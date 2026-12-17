# 任务卡模板（可选：把一条视频派给子代理时用）

**什么时候用**：视频 >60 分钟、帧多、需要核对多处画面，主上下文会被吃掉。这时把本模板填好存成 `WORK/task.md`，派发话术只有一句：

> 先读 `WORK/task.md`，按它执行。别复述，别补充。

**什么时候不用**：默认不用。单 agent 环境没有子代理能力时，原地按 SKILL.md 自己做即可，行为完全一致。

---

```markdown
# 任务卡

- 视频：{标题} · {时长} · {BVID}
- 类型：{tutorial|explainer|opinion|interview|mathcode}
  骨架：references/summary-template-{类型}.md
- 转写：{WORK}/transcript_col.md（**先读这份**）；要精查某句回 {WORK}/transcript.txt 的 [起-止]
- 帧索引：{WORK}/frames_index.txt（f_00012.jpg → 00:06:48，第三列是精确秒数）
- 拼图：{WORK}/sheets/sheet_001.jpg …（**只用来定位，不抄字**）
- 源信息：{WORK}/source.json（url / 原始分辨率；补图靠它）
- 输出：{STAGE}/{短名}-视频总结.md，图片放 {STAGE}/images/

## 硬规则（照做，别发挥）
- 先读 {WORK}/plan.json，按 images 配图，少图在 reason 说明。合计读图 ≤9。

- 图注格式：`*06:48 内容（1080P）*`，四段齐全
- 图片命名：用 `pick-images.py` 生成 `NN-HH-MM-SS-slug.jpg`，不要手写名字
- 数字必须标出处：`（画面 06:48）` 或 `（讲述 12:10）`，两者不能混
- 语音与画面冲突 → 以画面为准；都对不上写「存疑」+ 时间点
- 没有证据不补写；不确定就留白，别编

## 读图预算（硬约束，超了先说）

| 类型 | 上限 | 记法 |
| --- | --- | --- |
| 拼图 | ≤3 张 | 每次读完往 `{WORK}/readlog.txt` 追加 `sheet 1` |
| 单帧 | ≤6 张 | 追加 `frame 12` |
| 裁切 | ≤4 张 | 追加 `crop 1` |

顺序永远是：拼图定位 → 只对要写进正文的数字/公式回读单帧 → 认不清再 `crop-zoom.sh` 放大。

## 分层阅读与测量
写作前标注章节、必要画面和核查问题。先用拼图找步骤变化，再把单帧预算优先留给关键参数、冲突和最终结果。没有读图价值时可提前停止。记录读图类型与帧号。只用源高度标注画质，不能用放大后的高度。
教程用概览、知识地图、核心步骤、时间轴、追问。标明 AI 补充、存疑及原因。转写存档默认关闭。按 README 记录对照数据，未知指标留空。

## 完事必跑

```bash
python {skill}/scripts/check-notes.py "{STAGE}/{短名}-视频总结.md" --work "{WORK}" \
  --budget-log "{WORK}/readlog.txt"
# PASS 才算完；FAIL 自己修，别交给编排者猜
```

数学/代码类再加：

```bash
python {skill}/scripts/verify-code.py "{STAGE}/{短名}-视频总结.md"
```

## 禁止

- 改 `frames/`、`sheets/`、`source.json`
- 删素材、重新下载、联网
- 编造画面里没有的内容
- 把整段转写贴进正文
```
