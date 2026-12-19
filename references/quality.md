# 从素材预检到画面核对

先运行 `python3 scripts/material.py "URL或本地文件"`。链接默认匿名，画质列表是候选。字幕单列可用来源，弹幕不算字幕，标有字幕也需核对内容和分集。文件输入只读，公开标识为文件 SHA-256，不保存私人路径。仅字幕支持 SRT、VTT、ASS 的来源登记，内容复核和写作另做。

```bash
python3 scripts/plan.py standard tutorial > plan.json
PLAN=plan.json bash scripts/fetch-hd.sh "URL或本地文件" WORK
```

教程和数学代码默认目标 1080P，其余为 720P。低于目标退出 3，保留 WORK/decision.json。向用户说明实际档位和小字风险，可暂停、提供本地高清、改文字或仅本次低清预览。后台不做决定，不读浏览器。用户选择后重新生成计划并使用新 WORK，给 plan.py 加 `--choice preview` 或 `--choice text`。文字模式只登记来源，零图，正文说明缺少画面证据。旧接口 ALLOW_LOWRES=1 仅适用于无计划的单次预览。不要全局设置。

用 pick-images.py 选图。每张图下一非空行写 `*06:58 读取工作簿（480P）*`，以原生高度为准。在 STAGE/images.json 对照每张图的 step，逐字读对的字段填入 evidence 并将 review 从 pending 改为 verified。认不清填 unreadable，正文写明存疑及影响。不要据分辨率、OCR 或讲述自动核实。crop 为空表示全图，裁切时用源像素 [x,y,宽,高]。校验器检查尺寸、摘要、裁切范围及标注，不能替读者做实操。文件 PASS 允许保留预览，原目标完成还需核对画质和复核结果。仅文字降级和预览不能关闭原队列任务。

## 图片路径与补图

按 pick-images.py 实际打印的相对路径写图。新文件名保留中文、字母、数字、点、下划线和连字符，其余连续字符替换为连字符。重名自动追加 `-2` 等后缀。正文使用单行 Markdown 图片语法，例如 `![导入](images/01-00-00-01-导入.jpg)`。旧稿可以使用 `![](<images/01-00-00-01-导入 (1).jpg>)` 或 UTF-8 百分号编码。逐图记录的键使用解码后的实际相对路径。行内代码及代码块中的示例不算正文图片。

仅支持直属 images 目录的 .jpg。拒绝绝对图片路径、越界、重复编码和符号链接。WORK 可传含已有父目录的相对路径，脚本逐段检查后转换为绝对路径。发布后可以整体移动目录，保留正文与图片的相对位置。

缺图用 `bash scripts/refetch.sh WORK STAGE STAGE/index.md`。升级已有模糊图用新目录，以下命令复制原文并重取所有引用图片。按视频流起点计时，补图使用逐图记录的秒数，取该时刻或之后的首帧。同一图片引用多次只补一次。无精确记录时采用文件名整秒。缺图文件名须含序号、时、分、秒和说明，旧命名缺少时间时需先人工定位。人工核对图注、时间及逐图证据后再组装。不会自动复制转写。

```bash
python3 scripts/task.py init NEW_WORK
STAGE=$(python3 scripts/task.py stage NEW_WORK NEW_DEST)
bash scripts/refetch.sh NEW_WORK "$STAGE" OLD/index.md --revision
```

本地来源追加 `--input "原文件路径"`，明确接受本次预览才加 `--preview`。脚本核对来源标识、分集、起点与时长。不同文件哈希或从链接换成本地文件时需另起任务，先人工核对分集和时间轴。旧记录缺起点时按零秒比对，仍需人工确认。带临时访问参数的链接可能无法通过公开地址重新获取。
