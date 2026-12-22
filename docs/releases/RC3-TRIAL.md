# RC3 Linux 本地试用

2026-12-20 起，试用范围为本机 Linux。优先从一个真实需求开始，例如把一段获准的本地教程整理成能离线核对步骤的笔记。未指定素材时只做下方示例。浏览器接入保持关闭，不启动服务、不装用户脚本、不注册宿主、不接入真实队列。遵守[已知限制](RC3-LIMITS.md)。

## 直接开始

本工作区已备好隔离安装。每次在仓库根目录打开独立 Bash，运行下段。需要 Python 3.10+、Pillow、PyYAML、Bash 4.3+、ffmpeg 和 ffprobe。缺安装时先看下方“重新准备”。本地资料区不随 Git 克隆分发。

```bash
set -euo pipefail
umask 077
T=$(realpath ../视频总结/V4.5-验收/RC3-Linux试用)
export SKILL="$T/skill" PYTHON="$(command -v python3)" PYTHONDONTWRITEBYTECODE=1
export VIDEO_NOTES_QUEUE_DIR="$T/queue"
unset VIDEO_NOTES_TASK_ID PYTHONPATH
S="$SKILL/scripts"
source "$S/runtime.sh"
LIB_ARGS=()
"$PY" "$T/dist/package.py" verify "$SKILL"
cd "$T/工作区"
```

1. 看到 `OK 4.0.0rc3` 后，复制 `../反馈模板.md` 到 `../反馈/`，用日期和任务编号命名，例如 `cp -n ../反馈模板.md ../反馈/20261220-01.md`。先写成功条件。核对当前目录和 SKILL，明确让执行者使用这里的 SKILL.md，避免调用全局副本。
2. **实际试用**　只处理本次明确授权的素材副本。示例请求为“只总结指定本地视频，保留关键步骤、时间和截图，输出到新的目录，不入队、不入库”。按安装目录的 references/production.md 执行，保留默认选帧与九次读图。缺字幕或模型时记录缺口，不自行联网、降级或换片。需要模型处理私有素材时先核对授权。
3. **检查结果**　离线打开正文和图片，对照原片抽查一个关键操作或结论，记下时间、关键值和结果。若本次只想检索或追问，使用明确指定的库副本，记录是否找到正确章节及出处。无需为试用启用全部功能。
4. **结束**　记录完成或卡住的步骤、返工和具体证据，关闭本次 Bash 即可退出。保留本次工作区和反馈，勿用旧备份覆盖新稿。恢复时沿用原任务目录，先查状态，避免重复制作。若曾手动切换旧安装，按[回退说明](RC3-LIMITS.md)恢复，旧服务保持关闭。

## 无素材时的示例演练

在上面的会话运行。每次创建独立示例库及队列，退出子 shell 后不改变实际试用队列。示例地址仅作本地字符串，不下载。

```bash
(
  DEMO=$(mktemp -d "$T/演练/示例-XXXXXXXX")
  export VIDEO_NOTES_QUEUE_DIR="$DEMO/queue"
  LIB="$DEMO/库"
  "$PY" "$S/queue.py" add 'https://example.org/demo'
  "$PY" "$S/queue.py" list --json
  "$PY" "$S/library.py" --library "$LIB" init
  cp -r "$SKILL/examples/obsidian/Vault/." "$LIB/"
  "$PY" "$S/library.py" --library "$LIB" --json scan --dry-run
  "$PY" "$S/library.py" --library "$LIB" index
  "$PY" "$S/library.py" --library "$LIB" --json search A17
  "$PY" "$S/library.py" --library "$LIB" progress check --if-match missing --favorite
  "$PY" "$S/library.py" --library "$LIB" --json progress check
)
```

预期只有一条 pending，预览新增两篇（示例没有来源 ID，unknown 列出两篇属预期），检索命中 check 和 join，check 收藏为真。示例库中“查重”一篇的配图在 images/counts.jpg。此演练不验证真人阅读、真实素材制作或学习收益。

## 重新准备

冻结点为提交 `3f4f9a2794aeb7b7e4265463cc9aca86685e6ffa`，本地标签 `trial-linux-4.0.0rc3`。从可信仓库根执行，仅在新路径安装。已有试用时另取空闲目录并同步修改上方 T，保留旧目录。verify 忽略额外文件，发现未知改动时停止使用并从可信原包重新准备。

```bash
set -euo pipefail
umask 077
F=../视频总结/V4.5-验收/5b-rc3-final/交付
T=../视频总结/V4.5-验收/RC3-Linux试用
ZIP="$F/video-notes-4.0.0rc3.zip"
(cd "$F" && sha256sum -c SHA256SUMS)
echo "345168550a8d65599889d244efabe646e5a6ae55b0f85e4741a09a7bc47bc313  $ZIP" | sha256sum -c -
echo "4ffbe647905edf9e03a8dded75967c0b34af39ce64c0884b99a2f44593e37aed  $F/RC3-LIMITS.md" | sha256sum -c -
mkdir "$T"
mkdir "$T/dist" "$T/工作区" "$T/反馈" "$T/queue"
mkdir "$T/演练"
cp RC3-FEEDBACK.md "$T/反馈模板.md"
python3 -m zipfile -e "$ZIP" "$T/dist"
(cd "$T/dist" && sha256sum -c SHA256SUMS)
python3 "$T/dist/package.py" install "$T/dist/video-notes.zip" fb72c62de2d94669dddac99d53c499ebcbb9101438c888745b5c324c287d0996 "$T/skill"
PYTHON="$(command -v python3)" VIDEO_NOTES_QUEUE_DIR="$T/queue" PYTHONDONTWRITEBYTECODE=1 bash "$T/skill/scripts/selftest.sh"
```

## 反馈处理

每项结束后按[反馈模板](RC3-FEEDBACK.md)记录。遇到数据丢失、越界写入、隐私泄露或意外联网立即停用并保留现场，不重复触发。核心任务无法完成记阻塞，有替代办法记一般，易用性建议记体验。只在隔离副本复现安全可重复的问题。按影响和频率归并相同问题，保留任务编号与复验依据。

首次真实任务结束后复盘，严重问题随时处理。影响安全、数据完整性或核心流程的问题优先评估 RC4，体验建议汇总后再决定下一阶段。保留 RC3 标签、原包和摘要，修复另起版本。反馈默认仅本地保存，不自动提交、外发或发布。
