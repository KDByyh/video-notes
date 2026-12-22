# video-notes

**把视频做成能回到原片核对的 Markdown 图文笔记，再把多篇笔记串成一条学习路线。**

video-notes 是给 Codex、DSH 等智能体宿主使用的 Skill。你指定视频，脚本在本机处理字幕、转写、抽帧和索引，智能体结合画面写笔记、回答追问。单篇可以离线阅读，积累多篇后再按需启用知识库和 Obsidian。

[试读示例](#两笔订单为什么变成三行) · [快速开始](#快速开始) · [命令行手册](docs/cli.md) · [安装与迁移](INSTALL.md) · [全部文档](docs/README.md)

> **Linux 开发版 `4.0.0rc4.dev0`** · 尚未正式发布。知识卡片已进入当前源码，冻结的 [RC3 试用包](docs/releases/RC3-TRIAL.md) 不含此功能。Windows 和 macOS 尚未完成实机验收。

## 两笔订单为什么变成三行？

假设你看过两节数据整理课。第一节讲商品表查重，第二节讲订单合并。过了一个月，你只记得出问题的商品编号是 **A17**。

| 从哪里读 | 能找到什么 |
| --- | --- |
| [① 商品表能直接合并吗？](examples/obsidian/Vault/Videos/check/查重-视频总结.md) | A17 出现了两次。先检查规格，直接删行可能丢掉一种商品。 |
| [② 唯一键](examples/obsidian/Vault/Navigation/Concepts/唯一键-9a5aba2a7be46506.md) | 两节课分别叫它「唯一键」和「唯一标识列」。确认别名后，两个说法都能带你找到相关笔记。 |
| [③ 两笔订单为什么变成三行？](examples/obsidian/Vault/Videos/join/核对行数-视频总结.md) | A17 匹配两行，B08 匹配一行。若两表都有规格列，可以改用编号和规格一起匹配，再逐笔核对。 |

这是仓库自带的两篇虚构练习。直接点开就能串读，也可以[复制到 Obsidian](references/obsidian.md#先试两篇)。

## 从一段视频到一套笔记

- **看清关键操作。** 先扫拼图定位章节，再回看原尺寸画面，核对命令、公式、参数和操作结果。普通任务最多读图 9 次，重看也计入。脚本抽帧数和成品配图数单独计算。[画质与证据核对](references/quality.md)
- **按内容组织正文。** 教程写步骤和结果，科普梳理因果，评论区分主张与论据，访谈保留发言人，数学和代码标明推导或实现的画面依据。[五类写作模板](references/summary-template.md)
- **带着问题回查。** 按来源和分集查重，按关键词找到章节。比较多篇时保留出处和分歧。要核对原话，需有获准使用的对应转写。[单篇追问](references/followup.md) · [跨片比较](references/synthesis.md)
- **保留自己的学习记录。** Markdown 和相对路径图片可以一起搬走，SQLite 索引可以重建。收藏、进度和私人批注单独保存。导出前预览变更，遇到手改冲突会停下。[知识库](references/library.md) · [知识卡片](references/obsidian.md#按知识点阅读开发版)

**一次实际试用**中，3 篇视频笔记整理出 33 张带时间出处的知识卡片、3 张领域概览和 1 条七步学习路线。7 对卡片经确认后双向关联。助手撰写卡片，导出器按配置生成页面。这次检查覆盖 42 个页面的可达性和 216 个本地链接，尚未验证新版卡片的界面效果和学习收益。[试用记录](PROJECT-STATUS.md#首批试用与知识卡片)

## 快速开始

### 用示例试一次检索

在 Linux 上准备 Git、Python 3.10+ 和 venv。以下示例只用核心依赖，在临时目录建库，无需视频、模型、GPU 或 Obsidian。

```bash
git clone https://github.com/KDByyh/video-notes.git
cd video-notes
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements-core.txt

LIB="$(mktemp -d)/library"
python3 scripts/library.py --library "$LIB" init
cp -R examples/obsidian/Vault/Videos/. "$LIB/Videos/"
cp -R examples/obsidian/Vault/Navigation "$LIB/"
python3 scripts/library.py --library "$LIB" index
python3 scripts/library.py --library "$LIB" search A17 --per-note
```

搜索结果应包含上面的两篇笔记和命中章节。示例没有真实视频来源，建索引时会列入 `unknown`。

### 做自己的第一篇笔记

1. 准备 Bash 4.3+、FFmpeg 和 ffprobe。在上面的虚拟环境运行 `PYTHON="$(command -v python3)" bash scripts/selftest.sh`，确认输出 `SELFTEST PASS`。
2. 在能读图和运行命令的智能体会话中，指定仓库里的 [SKILL.md](SKILL.md) 和虚拟环境解释器。想让宿主长期发现技能，可[从源码构建](docs/cli.md#从源码构建离线包)后按[安装指南](INSTALL.md)注册。
3. 从素材所在工作区发出明确请求。将下面的路径换成自己的绝对路径。

> 请使用 `/path/to/video-notes/SKILL.md`，Python 解释器用 `/path/to/video-notes/.venv/bin/python3`。现在总结 `/path/to/demo.mp4`，字幕用同目录的 `demo.srt`。按步骤写出关键参数和操作结果，配上截图和时间点，看不清的地方标为待核对。

默认在当前工作区的 `视频总结/` 下生成独立目录。打开其中的 Markdown 阅读，分享时保留相对路径和 `images/`。[查看产物结构](docs/cli.md#产物结构)

| 如果你想…… | 需要做什么 |
| --- | --- |
| 处理 B 站链接或 BV 号 | 安装 [下载依赖](requirements-download.txt)，运行 `python3 scripts/downloader.py` 检查版本。**只发链接默认入队**，立即处理请说「现在总结」。[队列说明](references/queue.md) |
| 处理没有字幕的录屏 | 安装 [完整依赖](requirements.txt)，按[语音转写指南](references/speech.md)准备模型。可用 CPU，[NVIDIA GPU 加速](INSTALL.md#可选-gpu-转写)可选。 |
| 接着复习 | 指定笔记库，试着问「比较这三篇对合并条件的说法，列出各自出处」或「按收藏排一条学习路线，先预览」。[学习路线](references/synthesis.md) |

只处理有权使用的素材。远程取材默认匿名访问，可能拿不到高清画面。首次下载模型需要联网，宿主也可能将选中的文本和画面发送给模型。私人转写默认不归档，浏览器投递默认关闭。

## 参与开发

欢迎提交可复现的问题和改进建议。请附上版本、运行环境、最短复现步骤和预期结果，移除令牌、私人路径和未授权素材。修改前先看[开发与测试说明](AGENTS.md)。

[架构](docs/design/ARCHITECTURE.md) · [开发计划](docs/design/V4-PLAN.md) · [当前进度](PROJECT-STATUS.md) · [更新日志](CHANGELOG.md) · [MIT 许可](LICENSE)
