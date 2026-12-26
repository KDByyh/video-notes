<div align="center">
  <img src="docs/images/logo.svg" width="64" alt="">
  <h1>video-notes</h1>
  <p><strong>把视频整理成带截图和时间点的 Markdown 笔记，让不同课程里的同一个知识点连起来。</strong></p>
  <p>
    <img src="https://img.shields.io/badge/Linux-Bash_4.3%2B-243955" alt="Linux，Bash 4.3+">
    <img src="https://img.shields.io/badge/Python-3.10%2B-31639b" alt="Python 3.10+">
    <img src="https://img.shields.io/badge/v4.0-rc4.dev1-a35b13" alt="v4.0 开发版">
    <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-08796f" alt="MIT"></a>
  </p>
  <p><a href="examples/home-network/开始阅读.md"><strong>免安装试读</strong></a> · <a href="#快速开始">快速开始</a> · <a href="https://github.com/KDByyh/video-notes/raw/refs/heads/main/examples/home-network.zip">下载示例库</a> · <a href="docs/README.md">文档</a> · <a href="README.en.md">English</a></p>
</div>

给 Codex、DSH 等智能体用的 Skill。提供 B 站链接或本地视频，智能体结合讲解和画面写笔记。单篇可以离线读，积累多篇后再按需启用知识库和 Obsidian。

![Obsidian 左侧的 NAT 卡片对照两门课的时间点，右侧显示课程、卡片和学习路线的关系](docs/images/nat-graph.png)

## 能上网，为什么从外面连不回家？

打开 [NAT 卡片](examples/home-network/NAT.md)，你会看到两门课讲的是同一件事。

- [计算机网络速通 · 38:23](https://www.bilibili.com/video/BV1HGpY6XEdE/?t=2303) 讲路由器如何记录映射，再把响应送回发起请求的设备。
- [公网访问与内网穿透 · 02:07](https://www.bilibili.com/video/BV1Qq4y1w7F5/?t=127) 用手机上网举例。外面主动发起的新连接没有这条现成的映射。顺着[端口转发](examples/home-network/端口转发.md)继续读，就能看到入站规则如何起作用。

[跟着八个问题复习](examples/home-network/学习路线.md) · [下载纯 Markdown 示例库](https://github.com/KDByyh/video-notes/raw/refs/heads/main/examples/home-network.zip)

解压后用 Obsidian 打开「家庭网络示例」文件夹，从「开始阅读」进入。示例节选了 **2 篇笔记和 8 张卡片**，保留原片时间链接，未收录视频、字幕或原片截图。

<details>
<summary>看 9 秒演示 · 从 NAT 卡片回到视频笔记，再读端口转发</summary>

![按阅读顺序展示三个 Obsidian 页面](docs/images/read-through.gif)

[静态阅读](examples/home-network/NAT.md) · [查看搜索结果与学习路线](docs/images/nat-search.png)

</details>

## 为什么用 video-notes

| 你关心的问题 | 笔记里能看到什么 |
| --- | --- |
| 教程里的命令、公式和操作结果看清了吗？ | 先看拼图，再回看原尺寸关键画面。标出时间和存疑处，方便复核。[单篇图文示例](examples/illustrated/README.md) |
| 两门课说法不一样，应该信哪一个？ | 按章节追问、对照各自出处，保留分歧。确认同义词和关系后再串起卡片。[跨片比较](references/synthesis.md) |
| 收藏越来越多，从哪里开始复习？ | 按收藏和前置知识预览路线，单独记录进度、问题和批注。[学习记录](references/library.md#学习记录与统计) |
| 换电脑或换阅读器怎么办？ | 笔记和相对路径图片可以一起迁移，SQLite 索引可以重建。导出前先预览，遇到手改冲突会停下。[迁移指南](INSTALL.md#更新回退和卸载) |

<details>
<summary>查看完整试用库的关系图 · 5 篇视频笔记、41 张知识卡片、3 个领域、16 步学习路线</summary>

![脱敏试用库中的服务器与运维、计算机网络、远程访问三个领域](docs/images/library-graph.png)

这张图由试用库 52 个页面的标题和内部链接重建。图中还包含入口、导航和领域概览。公开下载包只提供家庭网络专题节选。

</details>

## 快速开始

**只想看效果？** 直接[在线试读](examples/home-network/开始阅读.md)。想在终端体验搜索，可以[用临时库检索 NAT](docs/cli.md#在临时库检索-nat)。

### 1. 安装 Skill

当前为 [Linux 开发版 4.0.0rc4.dev1](docs/releases/RC4-DEV1.md)，支持[只读核验 Obsidian 卡片库](references/obsidian.md#核验已导出的阅读库)。准备 Git、Bash 4.3+、Python 3.10+（含 venv）、FFmpeg 和 ffprobe。制作图文笔记需要能读图和执行命令的智能体。

```bash
git clone https://github.com/KDByyh/video-notes.git
cd video-notes
bash setup.sh codex
```

DSH 用户把最后一行换成 `bash setup.sh dsh`。[安装脚本](setup.sh)创建独立 Python 环境，安装核心依赖，通过自检后安装到所选宿主的技能目录。目标已存在时停止。[安装位置与清理](docs/cli.md#从源码安装) · [离线安装与升级](INSTALL.md)

### 2. 总结第一段视频

看到 `SELFTEST PASS` 和 `OK` 后，重新打开宿主会话。复制脚本最后输出的请求，保留技能路径和解释器路径。先用自己有权处理的录屏和配套字幕试一次。

> 现在总结当前目录的 demo.mp4，字幕用 demo.srt。按步骤写出关键参数和操作结果，配上截图和时间点，看不清的地方标为待核对。

打开工作区 `视频总结/` 下新生成的目录，阅读 Markdown，移动时连同 `images/` 一起保留。[查看产物结构](docs/cli.md#产物结构)

### 3. 按需扩展

如果要处理链接或没有字幕的录屏，先把安装输出的 `SKILL=...` 和 `PYTHON=...` 两行复制到 Bash 中执行。

```bash
# 处理远程链接
"$PYTHON" -m pip install -r "$SKILL/requirements-download.txt"
export VIDEO_NOTES_YTDLP="$(dirname "$PYTHON")/yt-dlp"
"$PYTHON" "$SKILL/scripts/downloader.py"

# 没有可用字幕时再安装转写依赖
"$PYTHON" -m pip install -r "$SKILL/requirements.txt"
```

在新的宿主会话中也要指定同一解释器和下载器路径。**只发链接默认加入待办**，想立即处理请说「现在总结这个视频」。[队列](references/queue.md) · [转写](references/speech.md) · [可选 GPU 加速](INSTALL.md#可选-gpu-转写)

已有多篇笔记后，可以指定知识库继续问：

> 在我的视频知识库里找出讲 NAT 的两门课，分别列出时间和例子。把待确认的概念关系列给我，先不写入。

> 根据我的收藏排一条学习路线，标出还缺哪些前置知识，先给我预览。

## 工作原理

```mermaid
flowchart LR
    A[视频] --> B[字幕或本地转写]
    A --> C[关键画面]
    B --> D[Markdown 图文笔记]
    C --> D
    D -. 可选 .-> E[本地知识库]
    E --> F[跨片追问与学习路线]
    E --> G[知识卡片与 Obsidian]
```

脚本负责素材处理、来源查重和索引。智能体按[五类模板](references/summary-template.md)组织内容，普通任务最多读图 **9 次**，重看也计入。抽帧数量、模型读图次数和成品配图数量分别统计。[画质与证据核对](references/quality.md)

## 常见问题

<details>
<summary>需要 Codex、Obsidian 或单独的 API Key 吗？</summary>

本机验证过 Codex 和 DSH 的技能发现。写作和读图由宿主提供，模型权限与费用取决于宿主。核心脚本无需额外的模型 API Key。阅读 Markdown 和本地检索都不需要 Obsidian。

</details>

<details>
<summary>支持哪些视频和系统？没有显卡能用吗？</summary>

可用本地视频、音频、核对过的字幕和 B 站链接或 BV 号。远程清晰度和字幕取决于实际可访问的资源。其他站点请先[预检](references/production.md)。CPU 可转写，NVIDIA GPU 可选。Windows、macOS 尚未完成实机验收。

</details>

<details>
<summary>处理一小时的视频要多久？</summary>

有可靠字幕就能跳过语音识别。没有字幕时，模型大小和设备会显著影响耗时，之后还要核对画面和写作。可参考[早期样本与测试条件](docs/research/performance.md)，目前没有统一的整片耗时保证。

</details>

<details>
<summary>哪些内容会联网？</summary>

仅处理有权使用的素材。文件、转写和索引在本机处理，安装依赖、获取远程素材或首次下载模型可能联网。宿主可能把选中的文字和画面发送给模型，处理敏感内容前请核对宿主设置。默认不归档私人转写，也不启用浏览器投递。

</details>

## 参与开发

欢迎在 [Issues](https://github.com/KDByyh/video-notes/issues) 提供版本、环境、最短复现步骤和预期结果。请先移除令牌、私人路径和未授权素材。

[开发与测试](AGENTS.md) · [架构](docs/design/ARCHITECTURE.md) · [进度](PROJECT-STATUS.md) · [更新日志](CHANGELOG.md) · [MIT 许可](LICENSE)
