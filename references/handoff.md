# DSH 逐片交接和用量

只有明确选用 DSH 并允许相应模型处理材料时才运行。先核实服务商和模型，路由失败时停止。按[单篇制作](production.md)准备工作目录。只向制作端提供获准材料及明确的来源与分集。模型只看转写时，另由复核者查原图。不要把私人库、凭据、整份会话或本地路径放进提问或发稿目录。

## 每片一次独立会话

先把制作要求与材料写入私有 INPUT 文件。建议在任务里写明下列要求。

> 仅返回一个 JSON 对象，不加围栏。note 是快速档 Markdown 草稿，domain 是领域，topics 是专题列表，items 按核心概念逐项给出。采用现有领域名称。每个 term 只出现一次，证据按时间分段，time 是原片累计 mm:ss，location 给出讲述、章节或画面位置。每个 point 只写本段能支持的内容。没有证据时给空数组和 defer 原因，暂不提关系。同义、应用等只给有理由的候选。不能从字幕推断画面已经核实。

示例结构如下。角色只填写自己能核实的字段，完整枚举和来源清单见[批次预检](obsidian.md#批次预检与候选证据)。

```json
{"note":"…","domain":"数学","topics":["概率论"],"items":[
  {"term":"先验概率","evidence":[{"time":"05:20","type":"定义","location":"职业比例讲述","point":"观察描述前先看两类人的占比。"}]},
  {"term":"连续分布","evidence":[],"defer":"仅在结尾预告"}
]}
```

在已配好目标模型的 headless 环境执行。RUN 为本片私有工作目录。WORK 必须来自本片，capture 以其中的 source.json 绑定来源和分集，新建子目录，仅保留最终 JSON 草稿和计量事件。DSH 自身的日志、账号和会话保存由宿主管理。使用 Web 界面时可另存最终 JSON，拿不到逐篇计量事件就记未知。重做使用新目录，勿覆盖既有证据。

```bash
set -o pipefail
dsh headless --json --permission-mode read-only --approval-policy never - < "$INPUT" | "$PY" "$S/handoff.py" capture "$RUN/dsh" --work "$WORK"
```

核对草稿与原片，将 domain、topics 和逐个 term 写入笔记文件头的 domain、topics、concepts。按单篇流程核图和发布。修正草稿时另存副本，核对时间和原词后再导出。DEST 为本片完整成稿，EVIDENCE 为库外独立目录，仅放逐篇交接 JSON。文件名在批内唯一。

```bash
mkdir -p "$EVIDENCE"
"$PY" "$S/handoff.py" export "$DEST" "$RUN/dsh/draft.json" "$EVIDENCE/01.json"
```

export 从已核对的 publication.json 和原稿取得来源、分集、笔记标识和指纹，校验原词覆盖与时间。交接绑定当前版本，batch-review 会复查指纹。旧版无指纹交接仍按原规则读取。新批次需另备完整 expected 清单，检查 missing_handoffs、缺证据、分歧和键冲突。助手按[知识关系审核](../SKILL.md#知识关系审核)逐条判断保留、合并或暂缓，记录理由和去向，仅在获准范围内写入。自动校验无法判断一句话是否确实出现在该时间点。

## 成本统计

私有清单 COST 按同一模型和统计范围组织。路径相对清单目录，每片一个 work，重做会话全部列入该片 events。只用受信任的本地清单。没有日志用空列表。elapsed_seconds、retries、interventions、peak_context 可省，均为非负整数。重试数按人工记录，DSH 内部尝试已汇入步骤用量。

```json
{"version":1,"model":"实际服务商/模型","scope":"转写到笔记草稿和候选证据","runs":[
  {"work":"01/work","events":["01/dsh/events.jsonl"],"elapsed_seconds":153,"interventions":0}
]}
```

```bash
"$PY" "$S/handoff.py" cost "$COST"
```

只统计 `step_end.usage`。分别展示输入、输出、缓存读写、推理与供应商总量，字段可能重叠，不能再次相加。每小时用整批用量除以整批原片小时数。最大单步输入不能代替上下文峰值。缺步骤用量、中断或没有记录时保留未知，完整会话的数字仍在 attempts 中。measured 只代表有输入输出统计的条数，不能证明任务成功。读图按工作目录 readlog 计次，可能包含复核者，不能归入某个模型的账单。不同模型、计量范围和处理版本分开比较。未采集的外部复核和本地计算不计入该模型用量。

## 恢复已完成的单步会话

若输出管道中断，确认本次 DSH 会话已落盘后，可对明确选定的单个 v4 会话执行恢复。仅支持一次模型请求、一轮、一步、无工具、无额外尝试的完整 JSON 回答。不得扫描其他会话或把恢复事件和原事件一起统计。需要 zstd 的仅是此解压示例。

```bash
set -o pipefail
zstd -dc -- "$SESSION_FILE" | "$PY" "$S/handoff.py" recover "$RUN/recovered" --work "$WORK"
```

核对 context.json 的 provider、model 与 elapsed_ms，后者仅覆盖对话轮次。比较 draft.json 和实际交接原词，使用恢复目录的 events.jsonl 计量。原始会话可能包含敏感材料，保持本地私有。

## 领域复核

制作前可在获准范围内只给领域名称列表。交接后查看 batch-review 的 domain_hints。它对尚未确认、没有卡片的原词列出其他领域的同名卡片或已确认别名。领域不同可能意味着概念不同，提示只供复核，不会自动改领域、生成同义规则或合并卡片。证据类型不能填关系类型，例如“对比”只能写在关系里。

## 选取前核对证据原话

在已有的 batch-review --incoming 和 --evidence 后加 `--transcripts 转写清单.json`。清单示例为 `{"version":1,"sources":{"bilibili:BV1234567890:p3":"p3.txt"}}`。逐篇核实分集和文件对应关系，把逐句 transcript.txt 复制到清单同目录并按清单命名。只在本地保存含原话的报告。

1. 先不传 --selection。查看 evidence_audit 的主张、原词、来源和 lines。这里只列起点后 30 秒内开始的句子，不含第 30 秒。核对主张方向、数值和适用条件。只有术语、语音误识别或跨段时另查上下文和画面，必要时在副本改时间、缩小主张或拆分证据，重新预检。
2. 对逐条核实的证据，用当前 key 和窗口内一行的连续原话生成 `{"version":1,"quotes":{"摘要键":"原话摘录"}}`。不能批量取首句代替核实。未确认的留空不选。
3. 保留 --transcripts，增加 `--verified-evidence 复核.json --selection 选取.json`。所选序号都须通过，摘录不匹配或旧键会阻止生成增量。键绑定来源、笔记指纹、概念、证据与窗口原文。脚本只检查摘录存在和版本，语义、关系与卡片综合说明由助手对照原片核实。省略转写选项时沿用原有结构检查。
