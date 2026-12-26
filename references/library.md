# 可选本地知识库

用户明确选库时再使用。普通单篇不需要库。先按[入口](../SKILL.md#从当前工作区执行)初始化，示例使用 Bash。只扫描所选库的公开笔记目录，私人转写、批注和原片留在公开目录外。示例中的 LIB 按实际库路径设置。

## 初始化与导入

```bash
LIB="知识库"
"$PY" "$S/library.py" --library "$LIB" init
# 将选定笔记目录的副本放在 "$LIB/Videos/" 下，每篇独立一个目录，保留图片和来源文件。
"$PY" "$S/library.py" --library "$LIB" --json scan --dry-run
"$PY" "$S/library.py" --library "$LIB" index
```

已有公开目录时，初始化改用 `init --videos "课程/笔记"`。路径相对库根，不能指定库根自身。初始化只建配置和目录，已有配置会报冲突。扫描仅匹配 index.md 与 *-视频总结.md，忽略隐藏目录、images 和 Learning。目录中符合命名的旧稿即使没有文件头也会被索引，先检查预览范围。扫描不执行笔记中的命令。

- added、changed、removed 分别列出新增、变更、失效路径。unsupported 为未支持版本，跳过。conflicts 为重复 ID、文件摘要不符等，解决后再更新。
- unknown 表示来源不明，不能用同标题判断重复。provisional 表示缺少稳定笔记标识。临时 ID 由来源与正文文件摘要计算，正文变更后可能改变。确认前只用于查阅。
- 先用 `"$PY" "$S/metadata.py" "$NOTE" --library "$LIB"` 只读预览。人工核对后用 `"$PY" "$S/metadata.py" "$NOTE" --library "$LIB" --confirm-source "$SOURCE_ID"` 保存映射，再运行 index。原文件不改写。目录改名后，旧路径消失且能独立确认来源、文件摘要一致、映射唯一时可恢复原 ID。只有映射而无来源证据时需要重新确认。已发布目录保持内部文件名及内容不变。

## 检索与查重

```bash
"$PY" "$S/library.py" --library "$LIB" --json find-source 'https://www.bilibili.com/video/BV1234567890?p=2'
"$PY" "$S/library.py" --library "$LIB" --json search '合并数据' --limit 3 --length 180
"$PY" "$S/library.py" --library "$LIB" show NOTE_ID --chapter 1
"$PY" "$S/library.py" --library "$LIB" related NOTE_ID
```

查询读取最近一次成功更新的索引。外部增删改后先运行 index。find-source 支持公开链接、BV 号、来源键或用户指定的本地原片路径。查询本地原片时只计算 SHA-256。命中后展示已有笔记，让用户选择查看、继续追问或明确另建修订。来源不明时先核对，不能据此判定没有重复。

search 匹配标题、标签、领域、专题、概念、别名或正文，返回相对路径、章节、片段与可用时间。时间来自章节中靠近命中的文字标记，引用时回到原文核实。show 接受章节标题或从 0 起的 ordinal。related 显示共享概念或同名候选，见[确认关系](#确认关系)。默认最多 5 条、每段 240 字，允许 1～50 条、1～4000 字。无结果返回空数组及建议。

加 --json 取得 ok、code 和对应数据。成功含无命中退出 0，运行或数据库错误退出 1，缺配置、缺索引或用法错误退出 2，冲突或内容错误退出 3。参数解析错误由 argparse 输出用法。

追问已有笔记时，按[单篇分段追问](followup.md)使用 search --per-note，每篇最多展示一处命中。再用 followup 核对选定章节，默认不读私有存档。

比较多篇或根据收藏安排学习时，见[跨片比较与收藏学习路线](synthesis.md)。compare 按片段编号核对出处，route 默认只读。

## 发布与恢复

1. 制作前核对扫描差异，更新索引并用 find-source 查来源。队列仅认领用户选中的一项，按[队列指南](queue.md#认领与恢复)用 LIB_ARGS 传入库路径。同源已入库时保留 pending。如明确另建修订，额外传 `--revision-of 前版ID` 并按[修订流程](quality.md#图片路径与补图)使用新任务和新目录。存在库内映射时给 refetch.sh 加 --library。继续沿用稳定任务 ID。
2. 用 task.py stage 指定库的公开笔记目录下全新目标。运行 `bash "$S/assemble-notes.sh" "$WORK" "$STAGE" --library "$LIB"`。PUBLISHED 或 REUSED 表示成品已发布或通过复验，INDEXED 表示索引更新成功。队列仍按内容核对和原目标是否完成决定 done。
3. 索引失败保留成品，查看警告和 .video-notes/rebuild.pending。排除冲突后单独运行 `"$PY" "$S/library.py" --library "$LIB" rebuild`，不要重新下载或发布。保留 config.json 和 mappings，重建只替换 index.sqlite。临时库需要额外磁盘空间。
4. SQLite 启用 FTS5 且中文三字片段探测通过时加速长词搜索，短词或缺少能力时回退规范化子串匹配。可用 `rebuild --no-fts` 强制回退。索引包含可读正文，请同笔记一起保护。

## 学习记录与统计

先用 search 或 find-source 确定唯一一篇，将 NOTE_ID 设为完整的 note_id。只选择符合请求的命令，不要整段执行。只有明确要求记录或更改时才写入。临时 ID 可查阅，写入前先按上文确认来源映射并更新索引。

```bash
# 只读，返回当前记录的 fingerprint，尚无记录时为 missing
"$PY" "$S/library.py" --library "$LIB" --json progress "$NOTE_ID"

# 首次写入示例，若已有记录请使用刚读到的指纹
"$PY" "$S/library.py" --library "$LIB" progress "$NOTE_ID" --if-match missing \
  --status reading --favorite --touch --question "合并前如何核对空值？"

# 每次写入前将 FINGERPRINT 设为刚读取的 fingerprint，写后重新读取核对
"$PY" "$S/library.py" --library "$LIB" progress "$NOTE_ID" --if-match "$FINGERPRINT" --comment "复习时先独立做一遍。"
"$PY" "$S/library.py" --library "$LIB" progress "$NOTE_ID" --private
"$PY" "$S/library.py" --library "$LIB" progress "$NOTE_ID" --if-match "$FINGERPRINT" --resolve 1
"$PY" "$S/library.py" --library "$LIB" progress "$NOTE_ID" --if-match "$FINGERPRINT" --status done --no-favorite
"$PY" "$S/library.py" --library "$LIB" stats --limit 5
```

- 阅读状态可在 unread、reading、done 之间双向切换，和队列处理状态独立。只读、收藏、批注、改状态都不会自动更新阅读时间。--touch 记录当前时间，补录用 `--last-read "2026-12-18T18:30:00+08:00"`，保存和显示统一为 UTC。
- 默认展示状态、收藏、最近阅读、待解决问题数和指纹。--private 显示单篇批注、手写区及问题原文。问题编号从 1 开始，标为已解决仍保留原文和编号。依赖上一次读取的操作请带 --if-match 和当时的指纹，尤其是按编号解决问题。冲突退出 3，重新读取并核对差异后再修改。
- stats 对已索引的笔记汇总阅读状态、领域、收藏数与待解决问题数。最近阅读默认显示 5 条，可选 1～50 条。手动增删改正文、移动单篇后先运行 index。学习记录的改动直接生效。
- 私人记录在库根的 `Learning/<note_id>.md`，独立于发布目录。请备份该目录和 .video-notes/mappings，重建索引无法找回被删除的学习记录。迁移时整库移动。正文下方可手写，更新保留现有手写文本和未知 YAML 字段值，文件头注释及排版可能变化。
- 学习记录使用本地明文。分享单篇只分享对应的公开笔记目录，检查同步范围。命令行参数可能出现在终端历史中，敏感批注可直接在学习记录正文中填写。默认不将私人内容加入搜索或跨片回答。

## 通用 Markdown 导航

用普通阅读器打开库根的 `Navigation/index.md`。从领域、专题或概念进入原稿，也可走「单篇导航 → 概念 → 另一篇笔记」。单篇导航提供原稿链接和前四个子标题。无需插件。生成操作只管理 Navigation 内的页面，不向已发布正文追加链接。

### 确认关系

领域和专题默认取自已核对的公开文件头 domain 和 topics。概念来自 concepts，必须在对应领域的规则中匹配才生成概念页。由助手按[知识关系审核](../SKILL.md#知识关系审核)核实概念和别名，只在用户授权的目标库写入 `.video-notes/relations.json`。以下示例假定两篇表格笔记的原称分别为“联接”和“连接”，网络课程也使用“连接”。

```json
{
  "version": 1,
  "concepts": [
    {"domain": "表格", "name": "数据连接", "aliases": ["联接", "连接"]},
    {"domain": "网络", "name": "连接"}
  ],
  "notes": {
    "sample_a": {"domain": "表格", "topics": ["订单核对"], "concepts": ["联接"]},
    "sample_b": {"domain": "表格", "topics": ["订单核对"], "concepts": ["连接"]}
  }
}
```

- 已有合适的笔记文件头时省略 notes。需要补录或消歧时将示例键替换为实际稳定 note_id。只覆盖列出的分类字段，列表整项替换。原始文件保持不变。覆盖的领域也用于 stats。迁移与备份时带上规则文件。
- 匹配区分大小写，去掉首尾空白。不同领域可使用相同名称。同一领域内一个名称只能指向一个概念，冲突时停止索引更新。若同领域内一词多义，为各义项起不同规范名，逐篇指定，避免将歧义词列为公共别名。
- 笔记文件头 aliases 仅作笔记检索。术语纠错表不提供概念关系。没有规则文件时，related 只给同一领域下的同名候选，shared 中 confirmed 为 false。配置后只返回已确认的共享概念。未匹配词保留在搜索和 unconfirmed 报告中，未被引用的概念不建空页。

### 预览与更新

```bash
"$PY" "$S/library.py" --library "$LIB" --json scan --dry-run
"$PY" "$S/library.py" --library "$LIB" index
"$PY" "$S/library.py" --library "$LIB" --json navigate --dry-run
```

核对差异，只有明确要求生成或更新导航时才执行下段。

```bash
"$PY" "$S/library.py" --library "$LIB" navigate --apply
```

从 2b 或 2c 升级时，scan 报告 upgrade，index 自动重建旧版索引。原稿或规则变更后再次执行上述步骤。navigate 默认只预览，检查 created、updated、removed 和 conflicts 后再应用。导航目录不得与公开笔记目录重叠。

只写内容有变化的页面，移除已经失效且校验通过的生成页。页面首行的隐藏标记校验路径和内容。有手改但本次无需更新的页面保留并列入 preserved。要改写手改页或覆盖同名用户文件时，预检报告冲突并退出 3。先另存个人内容，再将冲突页移出生成位置，重新预览。不要一边生成一边用其他程序保存这些页面。写入中断时重新预览并应用。

停止使用只需不再生成。可将 Navigation 整体移到库外保存，原稿、图片、学习记录和队列均可独立使用。分享前检查导航页内的标题、章节和分类信息。

另见 [Obsidian 中文指南](obsidian.md)，包含独立 Vault 导出、手改保护和退出步骤。
