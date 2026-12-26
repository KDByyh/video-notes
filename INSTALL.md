# video-notes 4.0.0rc4.dev1 离线安装与迁移

当前源码为 Linux 本地开发版，未正式发布。Linux、Bash 4.3+、Python 3.10+，抽帧和自检需要 ffmpeg、ffprobe。准备可信的同版 package.py、video-notes.zip 和 SHA256SUMS。核对来源后从交付目录执行。摘要用于发现损坏，不能证明发布者身份。安装目录和依赖环境、队列、库分开放置。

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

示例是临时试装。离线时使用已有依赖的解释器，或给 pip 加 --no-index 和 --find-links 指向预备好的轮子目录。verify 核对发行文件，忽略新增文件。脚本用 bash 或 Python 调用。按[入口](SKILL.md)从其他目录操作。远程另装 requirements-download.txt，显式设置 VIDEO_NOTES_YTDLP 为环境内 yt-dlp 绝对路径并运行 downloader.py。转写环境用 requirements.txt 和可用模型，NVIDIA 另见下文。可选 webhook 不自动启用。

## 更新已有卡片库

先将知识库和 Obsidian 阅读库连同隐藏文件备份，试装到空目录。用副本按[导出核验](references/obsidian.md#核验已导出的阅读库)检查已有内容。旧版生成格式不同也可能出现差异，先检查清单和个人批注，再按增量流程处理。仅安装技能不会改写两库。

## Linux 宿主发现

在独立副本验证后再选择宿主。Codex 使用 CODEX_HOME 下的 skills/video-notes（默认 ~/.codex/skills/video-notes），DSH 使用 DSH_HOME 下的 skills/video-notes（默认 ~/.dsh/skills/video-notes）。确保 SKILL.md 就在该目录内。先移走旧版再切换，备份不要留在扫描目录内。重新打开会话查看技能列表，核对名称、描述与加载路径。已验证本机 Codex app-server 的技能列表和 DSH 文件系统注册表，未验证模型能否自动选中任意说法。

## 可选浏览器投递（默认关闭）

安装不会启动监听、注册计划任务或安装用户脚本。普通使用直接走命令行队列。升级前先停止旧服务。保留原队列、令牌和私人配置，不合并旧版脚本。若曾启用旧版浏览器脚本，停用旧副本后再选择是否启用新版。

手工测试时先选独立队列目录，服务和命令行都指定同一 VIDEO_NOTES_QUEUE_DIR。仅在明确需要时用 Python 前台运行 webhook/hook_server.py，在同一窗口按 Ctrl+C 退出。Windows 启动器也改为前台运行，需本机可用的 Python 3.10+，尚未实机验收。

- 只监听 127.0.0.1，默认端口 8765。GET /health 只返回 {"ok":true} 语义的存活状态，队列详情使用 scripts/queue.py list --json 查看。
- 显式启动时生成或复用私有 token.txt。浏览器模板未配置时不创建按钮。只在私人副本填写本机生成的 32 位十六进制令牌，不提交或转发含令牌的副本。
- /hook 投递要求唯一有效的 X-Token。带 Origin 时仅接受 https://www.bilibili.com 和 https://bilibili.com 的精确值。无 Origin 的本地请求同样需要令牌。请求体需固定长度，最大 64 KiB。拒绝的请求不入队。浏览器扩展若发送其他来源，将被拒绝，请改用命令行。
- 实际浏览器扩展、Windows 与 macOS 尚未验证。只在已授权的本地环境处理获准的视频链接。

## 可选 GPU 转写

先在实际执行环境检查 nvidia-smi 和 CTranslate2 设备数。Linux 已用独立 Python 环境、CUDA 12 运行库和 cuDNN 9 验证。按需在含 requirements.txt 依赖的环境安装下列库，动态库搜索路径仅在子进程内设置。AUDIO 为已授权音频，OUT 为新目录。

```bash
"$PYTHON" -m pip install -r "$SKILL/requirements-cuda.txt"
"$PYTHON" -c 'import ctranslate2 as c; print(c.get_cuda_device_count())'
(
  LIBS=$("$PYTHON" -c 'import site, pathlib; print(":".join(str(p) for d in site.getsitepackages() for p in pathlib.Path(d,"nvidia").glob("*/lib") if p.is_dir()))')
  if [ -n "$LIBS" ]; then export LD_LIBRARY_PATH="$LIBS${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"; fi
  "$PYTHON" "$SKILL/scripts/transcribe.py" "$AUDIO" --out "$OUT" --device cuda --single-attempt --diagnostics
)
```

检查 transcript.diagnostics.json 的 device、precision、fallback，实际 device 为 cuda 才算 GPU 成功。诊断含原文，保留在私有目录。普通 auto 模式允许回退。Windows 使用 DLL 搜索路径，未在本轮实机验证。

## 更新、回退和卸载

1. 停止正在处理的任务和可选服务，备份原技能、环境、队列、库和私有证据。保留旧版本的安装器和清单。新版本在另一个新目录按上文安装、自检。先临时切换 SKILL 和 PYTHON，宿主使用固定路径时先将旧目录移出扫描范围，再将新技能目录移入空位。不要合并目录。
2. 用完整旧库副本设置 LIB，保留隐藏配置。在副本上执行下列预览。没有配置的旧稿先照[导入说明](references/library.md)在空库初始化并复制稿件。检查来源缺失、临时 ID、冲突、删除和不支持版本。有疑问时停止。确认后仅在副本运行 index，复查检索、分集和学习记录后再切换库路径。
3. 回退时停用新版，恢复旧路径、解释器和未动过的原库。先另存期间的新稿与队列变更，逐项核对，不用旧备份覆盖现状。卸载时解除宿主注册、停止可选服务并移出技能目录。核查手改及新增文件后再自行清理独占的版本和环境。保留全局队列、私人存档、工作区、知识库与 Vault。

```bash
"$PYTHON" "$SKILL/scripts/library.py" --library "$LIB" --json scan --dry-run
```
