# 投递和队列

先按[入口](../SKILL.md#从当前工作区执行)初始化。队列跨工作区，默认在用户主目录的 `.dsh/video-notes-hook/`。只有隔离测试或用户指定其他队列时设置 VIDEO_NOTES_QUEUE_DIR。命令不要求 webhook 正在运行。

## 只入队或查看

把 URL 设为用户给出的公开视频链接。裸 BV 号先补全为 `https://www.bilibili.com/video/BV号`，保留明确的分集参数。不要投递私人路径或带凭据的地址。只投递时执行下一条，返回 ID 后结束。

```bash
"$PY" "$S/queue.py" add "$URL"
```

查看待办用 `"$PY" "$S/queue.py" list --json`。查看历史或恢复用 list --all --json。队列不存在时 list 退出 2，核对环境与路径。path 会创建空队列，不能用它判断原来是否存在。未明确要求不迁移或删除记录。

## 认领与恢复

1. 仅处理用户指定项。批量请求先固定本次选择的 ID，后来投递的条目留待下次。核对 URL 和分集，把 KEY 设为选中 ID，老记录也可用当前行号。指定库时先[查重](library.md#发布与恢复)，沿用 LIB_ARGS。确认另建修订才在 claim 追加 --revision-of 和前版 ID。
2. 每条用独立会话。在创建 WORK **之前**执行认领。失败即停止该项，不得用空 ID 开工。

```bash
VIDEO_NOTES_TASK_ID=$("$PY" "$S/queue.py" claim "$KEY" "${LIB_ARGS[@]}") || exit 1
export VIDEO_NOTES_TASK_ID
```

3. 把 INPUT 设为原记录 URL，按[单篇制作](production.md)执行。中断后先从历史和 WORK/.task.json 核对稳定 ID。已是 processing 时不要再次 claim，在新会话初始化后用 `export VIDEO_NOTES_TASK_ID="$KEY"` 恢复，KEY 必须是原稳定 ID。修复可恢复错误，待选择时保留 processing 和任务路径。
4. 仅在内容已核对、原目标满足且发布返回 PUBLISHED 或 REUSED 后，用原 ID 与最终目录结单。仅文字降级、低清预览或未核实的图文稿不能结单。阅读记录 done 与队列状态互不替代。

```bash
"$PY" "$S/queue.py" done "$VIDEO_NOTES_TASK_ID" --out "$DEST"
```

确认本次失败才改用 `"$PY" "$S/queue.py" fail "$VIDEO_NOTES_TASK_ID" --note "$REASON"`，原因不含凭据。两种回写互斥。完成本项后清除 VIDEO_NOTES_TASK_ID。退出 1 时核对身份、发布记录和错误行号，保存原始队列，不跳过损坏行重写。不因回写失败重复下载或发布。
