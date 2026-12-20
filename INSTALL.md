# video-notes 4.0.0rc1 离线安装与迁移

当前为 Linux 本地发布候选，未正式发布。Linux、Bash 4.3+、Python 3.10+，抽帧和自检需要 ffmpeg、ffprobe。准备可信的同版 package.py、video-notes.zip 和 SHA256SUMS。核对来源后从交付目录执行。摘要用于发现损坏，不能证明发布者身份。安装目录和依赖环境、队列、库分开放置。

```bash
set -eu
sha256sum -c SHA256SUMS
BASE=$(mktemp -d)
SKILL="$BASE/video-notes"
python3 package.py install video-notes.zip "$(awk '$2=="video-notes.zip"{print $1}' SHA256SUMS)" "$SKILL"
python3 package.py verify "$SKILL"
python3 -m venv "$BASE/env"
export PYTHON="$BASE/env/bin/python"
"$PYTHON" -m pip install -r "$SKILL/requirements-core.txt"
bash "$SKILL/scripts/selftest.sh"
```

示例是临时试装。离线时使用已有依赖的解释器，或给 pip 加 --no-index 和 --find-links 指向预备好的轮子目录。verify 核对发行文件，忽略新增文件。脚本用 bash 或 Python 调用。按[入口](SKILL.md)从其他目录操作。远程另装 requirements-download.txt，显式设置 VIDEO_NOTES_YTDLP 为环境内 yt-dlp 绝对路径并运行 downloader.py。转写环境用 requirements.txt 和可用模型，Windows NVIDIA 另见 requirements-cuda.txt。可选 webhook 不自动启用。未验证其他平台和宿主自动发现。

## 更新、回退和卸载

1. 停止正在处理的任务和可选服务，备份原技能、环境、队列、库和私有证据。保留旧版本的安装器和清单。新版本在另一个新目录按上文安装、自检。先临时切换 SKILL 和 PYTHON，宿主使用固定路径时先将旧目录移出扫描范围，再将新技能目录移入空位。不要合并目录。
2. 用完整旧库副本设置 LIB，保留隐藏配置。在副本上执行下列预览。没有配置的旧稿先照[导入说明](references/library.md)在空库初始化并复制稿件。检查来源缺失、临时 ID、冲突、删除和不支持版本。有疑问时停止。确认后仅在副本运行 index，复查检索、分集和学习记录后再切换库路径。
3. 回退时停用新版，恢复旧路径、解释器和未动过的原库。先另存期间的新稿与队列变更，逐项核对，不用旧备份覆盖现状。卸载时解除宿主注册、停止可选服务并移出技能目录。核查手改及新增文件后再自行清理独占的版本和环境。保留全局队列、私人存档、工作区、知识库与 Vault。

```bash
"$PYTHON" "$SKILL/scripts/library.py" --library "$LIB" --json scan --dry-run
```
