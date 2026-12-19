# 可选本地知识库

用户明确选库时再使用。普通单篇不需要库。命令从 Skill 根目录运行，示例使用 Bash。仅在用户选定的公开笔记目录中操作，私人转写、批注和原片留在目录外。

## 初始化与导入

```bash
LIB="知识库"
python3 scripts/library.py --library "$LIB" init
# 将选定笔记目录的副本放在 "$LIB/Videos/" 下，每篇独立一个目录，保留图片和来源文件。
python3 scripts/library.py --library "$LIB" --json scan --dry-run
python3 scripts/library.py --library "$LIB" index
```

已有公开目录时，初始化改用 `init --videos "课程/笔记"`。路径相对库根，不能指定库根自身。初始化只建配置和目录，已有配置会报冲突。扫描仅匹配 index.md 与 *-视频总结.md，忽略隐藏目录、images 和 Learning。目录中符合命名的旧稿即使没有文件头也会被索引，先检查预览范围。扫描不执行笔记中的命令。

- added、changed、removed 分别列出新增、变更、失效路径。unsupported 为未支持版本，跳过。conflicts 为重复 ID、文件摘要不符等，解决后再更新。
- unknown 表示来源不明，不能用同标题判断重复。provisional 表示缺少稳定笔记标识。临时 ID 由来源与正文文件摘要计算，正文变更后可能改变。确认前只用于查阅。
- 人工核对后用 `python3 scripts/metadata.py NOTE --library "$LIB" --confirm-source SOURCE_ID` 保存映射，再运行 index。原文件不改写。目录改名后，旧路径消失且能独立确认来源、文件摘要一致、映射唯一时可恢复原 ID。只有映射而无来源证据时需要重新确认。已发布目录保持内部文件名及内容不变。

## 检索与查重

```bash
python3 scripts/library.py --library "$LIB" --json find-source 'https://www.bilibili.com/video/BV1234567890?p=2'
python3 scripts/library.py --library "$LIB" --json search '合并数据' --limit 3 --length 180
python3 scripts/library.py --library "$LIB" show NOTE_ID --chapter 1
python3 scripts/library.py --library "$LIB" related NOTE_ID
```

查询读取最近一次成功更新的索引。外部增删改后先运行 index。find-source 支持公开链接、BV 号、来源键或用户指定的本地原片路径。查询本地原片时只计算 SHA-256。命中后展示已有笔记，让用户选择查看、继续追问或明确另建修订。来源不明时先核对，不能据此判定没有重复。

search 匹配标题、标签、概念、别名或正文，返回相对路径、章节、片段与可用时间。时间来自章节中靠近命中的文字标记，引用时回到原文核实。show 接受章节标题或从 0 起的 ordinal。related 返回共享显式概念的候选，不能凭同名直接合并。默认最多 5 条、每段 240 字，允许 1～50 条、1～4000 字。无结果返回空数组及建议。

加 --json 取得 ok、code 和对应数据。成功含无命中退出 0，运行或数据库错误退出 1，缺配置、缺索引或用法错误退出 2，冲突或内容错误退出 3。参数解析错误由 argparse 输出用法。

## 发布与恢复

1. 处理前先查来源。队列仅认领用户选中的一项，给 `queue.py claim ID` 加 `--library "$LIB"`。同源已入库时保留 pending。如明确另建修订，额外传 `--revision-of 前版ID` 并按[修订流程](quality.md#图片路径与补图)使用新任务和新目录。存在库内映射时给 refetch.sh 加 --library。继续沿用稳定任务 ID。
2. 用 task.py stage 指定库的公开笔记目录下全新目标。运行 `bash scripts/assemble-notes.sh WORK "$STAGE" --library "$LIB"`。PUBLISHED 或 REUSED 表示成品已发布或通过复验，INDEXED 表示索引更新成功。队列仍按内容核对和原目标是否完成决定 done。
3. 索引失败保留成品，查看警告和 .video-notes/rebuild.pending。排除冲突后单独运行 `python3 scripts/library.py --library "$LIB" rebuild`，不要重新下载或发布。保留 config.json 和 mappings，重建只替换 index.sqlite。临时库需要额外磁盘空间。
4. SQLite 启用 FTS5 且中文三字片段探测通过时加速长词搜索，短词或缺少能力时回退规范化子串匹配。可用 `rebuild --no-fts` 强制回退。索引包含可读正文，请同笔记一起保护。
