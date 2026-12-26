# 在 Obsidian 里串读视频笔记

## 先试两篇

把 [Vault 示例](../examples/obsidian/Vault)整个复制到仓库外，在 Obsidian 中作为仓库打开副本。直接从 [查重](../examples/obsidian/Vault/Videos/check/查重-视频总结.md) 看图，点「唯一键」，再点「核对行数」。这两篇原创练习用虚构的商品和订单演示同一概念的两种叫法。普通 Markdown 阅读器也可沿链接走完。

## 新库与已有库

先按[入口](../SKILL.md#从当前工作区执行)初始化。下面用临时目录建一个空 Vault 和一份独立知识库。已有源库可跳过初始化，用自己的 LIB，参照[关系配置](library.md#通用-markdown-导航)确认概念后更新索引。已有 Vault 先在备份副本上试，把 VAULT 指向副本根，FOLDER 选库内专用子目录。两库不能互相包含。

```bash
ROOT=$(mktemp -d)
LIB="$ROOT/知识库"
VAULT="$ROOT/阅读库"
FOLDER="课程/公开"
mkdir "$VAULT"
"$PY" "$S/library.py" --library "$LIB" init
cp -R "$SKILL/examples/obsidian/Vault/Videos/." "$LIB/Videos/"
cp "$SKILL/examples/obsidian/relations.json" "$LIB/.video-notes/"
"$PY" "$S/library.py" --library "$LIB" index
```

每次导出都先预览。下面的 Bash 数组只在当前终端有效。

```bash
export_cmd=("$PY" "$S/library.py" --library "$LIB" obsidian --vault "$VAULT" --folder "$FOLDER")
"${export_cmd[@]}" --dry-run
```

核对 target、新增 created、更新 updated 和待确认概念 unconfirmed。复制输出的 token 替换下方占位符。预览变化会拒绝写入，重新核对后再应用。

```bash
"${export_cmd[@]}" --apply '替换为本次预览的token'
```

- 每次包含当前索引内全部公开稿。源库的 `Videos/check/查重-视频总结.md` 映射为 `课程/公开/Videos/check/查重-视频总结.md`，自定义公开目录同样保留。原文逐字节复制，只带正文实际引用的标准 `![说明](images/counts.jpg)` 形式的 JPG。缺图先修复。其他附件及自定义链接目标不自动收集。
- 入口为 `课程/公开/Navigation/index.md`。不需要提前运行 navigate。单篇导航链接到原稿和确认概念，概念页链接回相关稿件。普通发布稿无需添加反向链接。示例原稿另有手写链接，复用时请按实际路径调整。
- 不带 Learning、来源旁文件、数据库或转写，不动 .obsidian。正文和文件头本身可能含私人信息，导入有同步功能的库前请检查。
- 隐藏文件 `.video-notes-export.json` 记录上次导出的路径与摘要。手改或陌生同名文件列入 conflicts，整批停止。先保存个人修改，另选空目录或恢复上次副本后再预览。源端删除或改名后，旧路径列入 retained 并退出管理，仍可能出现在图里，核对后自行归档。逐文件原子替换，清单最后写。避免同时编辑，若写入中断请重新预览并检查冲突。

## 在局部关系图核对

1. 从单篇导航 check 打开命令面板，搜索「局部关系图」或 Open local graph。深度设 1，检查能否找到唯一键。进入唯一键节点，检查两篇原稿是否都在一跳内。
2. 回到 check，深度改为 2，沿唯一键查看另一篇。若图太密，关掉附件，先看一跳。点开节点核对正文。
3. 在图设置的分组中逐条添加下面的搜索条件，手动选色。使用示例原目录时去掉 `课程/公开/`，换目录时同步替换路径。颜色只辅助区分文件类型。

| 搜索条件 | 建议色 |
| --- | --- |
| `path:"课程/公开/Videos/"` | 蓝色，正文 |
| `path:"课程/公开/Navigation/Concepts/"` | 橙色，概念 |
| `path:"课程/公开/Navigation/Notes/"` | 绿色，单篇导航 |

参考 [Obsidian 关系图](https://obsidian.md/help/plugins/graph)与[搜索条件](https://obsidian.md/help/plugins/search)。使用核心功能即可。Linux Obsidian 1.15.1 已验证上述路径与深度。选中节点的高亮可能覆盖分组色，切换中心再看相邻节点。应用打开库时可能重排自身配置文件，先用副本试验。

## 退出

没有后台同步。停止导出即可停用。要解除管理，先预览退出，再用该次返回的 token 执行。

```bash
"${export_cmd[@]}" --detach
"${export_cmd[@]}" --detach --apply '替换为退出预览的token'
```

只移除导出清单。保留整个子目录就能继续从 Navigation/index.md 阅读。若要重新启用，选空目录，原有文件会受到同名保护。手动添加的配色可自行移除。

## 按知识点阅读（开发版）

用户选择知识卡片视图时使用。先按 [知识库指南](library.md)预览来源和索引，由助手按[知识关系审核](../SKILL.md#知识关系审核)复核概念、别名及跨领域关联，在授权范围内写规则。每个领域内的规范概念只写一次。内容和路线由助手基于实际来源编写，脚本只做校验和排版。保持已发布正文不动。

在源库的 `.video-notes/cards.json` 保存下列结构。键是稳定的本地卡片标识，视频键换成真实 note_id。示例假定仅一篇视频含一个已确认概念。

```json
{
  "version": 1,
  "title": "表格入门",
  "intro": "从一张表练习检查重复记录。",
  "titles": {"a": "核对订单"},
  "cards": {
    "key": {
      "domain": "表格", "name": "唯一键", "area": "数据处理", "topic": "清洗",
      "summary": "能唯一标识一行的一个字段或一组字段。",
      "sources": {"a": ["00:15", "按订单号分组，核对重复记录。"]}
    }
  },
  "route": [["key", "如何判断订单号够不够用？"]]
}
```

- domain、name 与索引确认记录一致。area、topic 是主归档目录。重名用 title 指定不同短名。titles 配置视频短名。用 links 对象记录已确认的跨卡片关联，键是目标卡片标识，值写双方都能理解的关系说明，只填一端。跨领域同词先消歧。
- 每张卡片先讲定义，再为每篇相关视频保留一条具体说明与累计分钟时间。重叠内容合并，观点分别归属，矛盾写在 dispute 并说明待查事项。仅在用户允许且必要时添加 extra，格式为 `[一句话, HTTPS 来源]`，先核对原始资料，最多 100 字。不要导入私人批注。route 可省略，内容足够时按依赖顺序编写问题。
- 增量更新先复用已有键与路径，补全新增来源，检查旧来源和个人批注。未审核和暂缓的关系不进入图谱。用户只需决定写入范围。只导出公开内容，卡片配置中写入的文字也会随库共享。

在独立空 Vault 下执行 `"$PY" "$S/library.py" --library "$LIB" --json obsidian --cards --vault "$VAULT" --folder . --dry-run`。也可指定专用子目录。检查生成文件、未确认词、冲突和遗留页，再将 --dry-run 换为 --apply 和本次 token。首次从普通视图迁移请先备份，避免同库重复。管理边界、手改冲突和退出方式同上。程序不删除旧页，也不改 .obsidian。更新后再预览，应无待写文件。

打开 00 使用说明 或 01 知识导航。视频平铺在「视频笔记」，图片在「附件」。用户自己的批注可放在独立笔记里引用卡片。卡片模式会重写标准图片路径，正文手写的其他相对链接需另行核对。

### 已有卡片库的增量更新

先备份源库和阅读库，按原流程查重、入库、确认概念与别名、更新索引。沿用原来的 Vault 和目录。用下列命令一次查看全部缺口。

```bash
"$PY" "$S/library.py" --library "$LIB" --json obsidian --cards --vault "$VAULT" --folder . --cards-gaps --dry-run
```

gaps 中 key 为空表示新概念，有键就复用原卡。missing 列出需回看原片补证的笔记 ID，review 列出与当前索引不一致的旧出处，先查明原因，保留原记录。unconfirmed 另行确认。检查只比较概念和出处归属，不能验证原片内容。

将核对好的新增项单独写进库外的增量文件。例如已有 key 卡片，新视频 b 提供了另一种适用条件。

```json
{
  "version": 1,
  "cards": {
    "key": {
      "sources": {"b": ["01:23", "分店各自编号时，用分店和订单号一起匹配。"]},
      "disputes": {"b": "两例的订单号唯一范围可能不同，需核对编号规则。"}
    }
  }
}
```

新卡按前例填写完整字段。可追加 titles、route 和助手审定保留的 links。关系只写一端。原有定义、出处、关系和待查事项不覆盖，重复提交相同值会跳过。分歧按来源写入 disputes，旧 dispute 保留。

```bash
"$PY" "$S/library.py" --library "$LIB" --json obsidian --cards --vault "$VAULT" --folder . --cards-patch 增量.json --dry-run
```

检查 additions、created、updated、preserved 和 conflicts，核准后将 --dry-run 换为 --apply 加本次 token。源库只合并 cards.json，阅读库只写变化文件。再次预览确认零新增、零更新。

增量模式保留无需更新的手改页。需更新时，仅在原生成正文逐字节不变时原样接回末尾批注。正文改动与更新重叠、受管文件丢失或旧 Markdown 页将退出管理时整批停止，先核对差异。普通全量导出仍严格检查手改。写入报错会尝试回滚，断电或进程中止后需核对备份。

### 核验已导出的阅读库

写入后用同一知识库、Vault 和导出目录运行。下例的 `.` 代表 Vault 根目录。命令只读，不生成应用令牌。

```bash
"$PY" "$S/library.py" --library "$LIB" --json obsidian --cards --vault "$VAULT" --folder . --cards-check --dry-run
```

命令重新生成预期内容，对照清单和磁盘文件。counts 列出预期笔记、卡片、受管文件、附件、主出处和关系对数。关系只计一端。退出码 0 表示受管部分一致。差异返回 3，先检查 conflicts 中的相对路径，保留备份，核实原因后再预览更新。

| 字段 | 判断依据 |
|---|---|
| missing | 预期文件不存在 |
| edited | 现有文件与清单不一致，或同名文件尚未受管 |
| stale | 清单与当前预期内容不符，或缺少对应记录 |
| obsolete | 清单仍记录当前已不生成的路径，不自动删除 |
| appended | 原生成 Markdown 完整保留，末尾有追加内容。仅此项不算冲突 |

同一路径可能有多项差异。命令不扫描未受管的个人笔记，不验证批注链接、知识判断或桌面渲染。缺卡或出处不符时先用 `--cards-gaps` 排查。核验通过仍须按原有预览流程更新，不能据此覆盖手改。

### 批次预检与候选证据

RC3 制作完毕后，先在已有索引最新的库上只读检查。INCOMING 是库外成稿目录，直接子目录每篇一份完整发布，EVIDENCE 是独立的逐篇 JSON 目录。首轮可省略 --evidence、--manifest。缺少明确清单时无法发现被遗漏的合集分集。

```bash
"$PY" "$S/library.py" --library "$LIB" --json batch-review --incoming "$INCOMING" --manifest "$LIST" --evidence "$EVIDENCE"
```

LIST 的 version 为 1，expected 列全预期来源键，包括跳过的分集。可选 source_aliases 形如 `{"bilibili:BV1234567890:p7":{"primary":"bilibili:BV1234567891:p1","reason":"人工比对后判断为同一内容"}}`。映射只提案，不能串联，也不替换已有来源。先查发布摘要、重复来源、缺集、同名和非法标题。存在文件或清单冲突时先修复再汇总证据。suggested_titles 可核准后作为增量 titles。matrix_body_lines 按去掉文件头的正文行号定位，卡片视图仅为简单标量矩阵加行内代码保护，保留原文和普通双链。

单篇交接示例。note_id、source_id 和领域、原词与成稿一致。正文未列出的概念先放在库外供助手查证。时间是累计分钟，区间末端可省。按需填写证据位置、候选键、关系、dispute 或暂缓理由 defer。一次提交可含多段证据。

```json
{"version":1,"note_id":"b","source_id":"bilibili:BV1234567890:p2","items":[
  {"domain":"表格","term":"唯一键","key":"key",
   "evidence":[{"time":"01:23","end":"01:40","type":"实例","point":"分店和订单号组合后再检查重复。","location":"正文第 3 段"}],
   "relations":[{"type":"应用","target":"数据连接","reason":"匹配前先核对标识是否唯一。"}]}
]}
```

证据类型为定义、预告、直觉、推导、实例、应用、条件或分歧。关系类型为同义、上下位、前置、组成、应用、推导、对比或关联。按领域和已确认别名归并。查看 groups 的 sources、missing_evidence、key_conflict、relations 和 disputes。候选同义词不参与自动合并。仅 OK 表示命令执行成功，缺交接、未确认原词和缺证据仍须复核。--cards-gaps 中 counts 单列未确认概念和已确认缺口。

按需给同一命令追加 --selection 选取文件，输出 proposed_concepts 和 proposed_patch 草稿，不写库。选取示例为 `{"version":1,"cards":{"key":{"domain":"表格","name":"唯一键","pick":{"b":0}}}}`。pick 指向该组每篇证据数组的下标，从 0 起，也可按下文选取多段。新卡还需 area、topic、summary，已有卡沿用键和定义。可选 links 由助手逐条审核，合并项保留证据且不重复连线。草稿不自动采纳关系、分歧或同义词。

助手审核后，先在获准的隔离副本导入、追加概念规则并更新索引。核准后可把来源提案作为 source_aliases 加入卡片补丁，后续开发版 find-source 会匹配主来源。可追加 domain_home 为 true，在阅读库首页按领域列视频并保留原介绍和路线。重新预览、检查冲突、验证重复应用。勿把局部规则数组覆盖到 relations.json。正式库需另获授权并备份。批次报告含笔记摘录，只留在本地。

### 卡片综合与多段回看

已有稿件复核时给 batch-review 加 --review-existing，仍以库外已发布目录为输入，只接受 note_id、来源和正文指纹一致的已入库稿件。它不会重新导入文件。新旧稿分批运行。使用 --selection 时，pick 中每篇可填一个序号或非空列表。新增来源以首项作主例，其余进入折叠区。已有来源保留主例，只选想补的段落，原例可省略。旧片断点和新证据起点相同但内容不同会报冲突。

先核实具体时间和例子。交接表可能把整段摘要重复填入多个时间点，先在工作副本拆开，每段只保留本段能支持的结论。分歧未解时保留双方条件，不把预告当推导。多片共有的机制写在综合理解，必要时加适用条件、容易混淆。无需填满三个栏目。refs 写本卡已有来源的笔记标识，综合理解至少两篇，导出自动标注序号。相关概念不自动认作同义词。

下面是已核对卡片的局部补丁示例。段落按笔记标识和累计开始时间追加，type 沿用交接类别，end 可省。折叠区按来源分组、按片内时间排列。不得用新值替换旧栏目、主例或同起点的补充段。

```json
{
  "version": 1,
  "cards": {
    "key": {
      "sections": {
        "综合理解": {"text": "判断编号是否唯一，先看它在哪个范围内分配。", "refs": ["a", "b"]},
        "适用条件": {"text": "各店独立编号时还要加上分店标识。", "refs": ["b"]}
      },
      "segments": {
        "b": {"03:10": {"end": "03:24", "type": "实例", "point": "合并两家分店的数据后再次检查重复。"}}
      }
    }
  }
}
```

选取文件也可直接给卡片提供 sections，由程序和 pick 一起转成草稿。写入前核对生成的证据、冲突和预览指纹。没有追加内容的卡片沿用原排版。
