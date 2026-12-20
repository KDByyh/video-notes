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
