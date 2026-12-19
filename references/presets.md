# 抽帧预设

选片前依据内容类型生成计划。以 WORK/plan.json 的 extract 为准。以下是 [plan.py](../scripts/plan.py) 的默认值，抽帧数量、成品图数与模型读图次数分开计算。

| 主类型 | 预设 | 宽度 | 模式 | 帧上限 |
| --- | --- | --- | --- | --- |
| interview、opinion | talk | 1280 | interval | 48 |
| tutorial | screen | 1920 | interval | 64 |
| explainer | board | 1920 | interval | 72 |
| math-code | math-code | 1920 | stable | 150 |

- auto 间隔按整片分段，在各段中点附近选原帧。长视频不用 scene，避免提前截断。拼图只定位，不从小图抄字。
- 数学或代码强制 stable，检测变化后延迟取帧并检查相邻画面。默认 SETTLE=3 秒。静止不保证写完，仍须确认关键符号。禁止靠语音补公式。
- 输出宽度不证明原生清晰度。画质不足按[画质指南](quality.md)处理。所有任务累计拼图 ≤3、单帧 ≤6、裁切 ≤4、合计 ≤9 次，重看也计入。
