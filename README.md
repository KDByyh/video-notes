# video-notes

把 B 站（或任何 yt-dlp 支持的站点）的视频，变成一份**能直接读的 Markdown 笔记 + 看得清的关键截图**，并在收尾时删掉下载的音视频。

一个 DSH（DeepSeek Harness）skill，纯本地运行：`yt-dlp` 下载、`ffmpeg` 抽帧、`faster-whisper` 转写（有 GPU 就用 GPU），不依赖任何云服务。

---

## 它解决什么问题

| 常见做法 | 问题 |
| --- | --- |
| 平台自带字幕 | 常常没有；有也不带画面信息 |
| 逐帧截图人工看 | 两小时的课看一天 |
| 直接让模型看整段视频 | token 爆炸，且模型容易只记住开头 |
| 语音转写丢进模型 | 四五千行碎片稿，读稿比看视频还慢 |

这个 skill 的做法：**先降采样，再两遍读**。抽帧按「时长/上限」均匀取几十张、拼成 4×4 接触印相纸先扫结构，只对要写进笔记的数字和结论回读全分辨率单帧；转写稿按 20~30 秒合并成可读段落后再交给模型。

## 实测效果

以 110 分钟、无字幕、1080P 的 Git 教程为例：

| 环节 | 传统做法 | 本 skill |
| --- | --- | --- |
| 素材准备 | — | 1 分钟（1080P 下载约 11 秒 + 抽帧） |
| 语音转写 | CPU 逐句 32 分钟 | GPU 约 4~6 分钟；有站方字幕则近 0 |
| 读稿 | 4577 行逐句 | 259 行合并稿 |
| 读图 | 每帧一次请求 | 3 张拼图 + 5 张单帧 |
| 总耗时 | 60~90 分钟 | **8~15 分钟** |

产物示例：`视频总结/Git-GitHub入门-BV1LwHv6LEYz/`，14 张 1920×1080 截图，终端命令逐字可读。

---

## 安装

```bash
# 1) 放到用户级 skill 目录（无需重启 DSH，watcher 会自动发现）
git clone https://github.com/KDByyh/video-notes.git \
  ~/.dsh/skills/video-notes        # Windows: %USERPROFILE%\.dsh\skills\video-notes
```

依赖：

| 工具 | 用途 | 检查 |
| --- | --- | --- |
| `yt-dlp` | 下载视频/音频/字幕 | `yt-dlp --version` |
| `ffmpeg` + `ffprobe` | 抽帧、拼图、探测分辨率 | `ffmpeg -version` |
| Python 3.10+ | 转写与合并脚本 | `python -V` |
| `faster-whisper` | 语音转写（可选，有站方字幕时不需要） | `python -c "import faster_whisper"` |

```bash
pip install faster-whisper            # 需要 GPU 时另装对应 CUDA 版 CTranslate2
```

> 国内网络：脚本默认把 `HF_ENDPOINT` 指向 `hf-mirror.com`，避免模型下载卡住。想用官方源就自己 export 覆盖。

---

## 使用

### 在 DSH 里用（推荐）

把链接发过去，并点明 skill 名，避免和内置的视频总结 skill 抢：

```
用 video-notes 总结这个视频：https://www.bilibili.com/video/BVxxxxxxxxx/
```

可以追加要求：

| 你说 | 效果 |
| --- | --- |
| quick 过一遍 | 合并稿 + 章节骨架 + 5 张图，5~8 分钟 |
| 这是软件演示，注意界面 | 选 screen 档，1920 宽 |
| 只看 12:00–18:00 | 只抽这一段 |
| 图片少一点 | 压到 6~8 张 |

### 手动跑（不消耗模型）

```bash
S=~/.dsh/skills/video-notes/scripts

# 1) 高清帧（EVERY 给 auto 就按 时长/MAXF 自动算，一次铺满全片）
bash $S/fetch-hd.sh "https://www.bilibili.com/video/BVxxx/" ./work auto 1920 interval

# 2) 转写（GPU 自动降级到 CPU）
python $S/transcribe.py ./work/audio.m4a --out ./work --model medium --lang zh

# 3) 已有转写稿时，只做合并 + 术语替换
python $S/merge-transcript.py ./work/transcript.txt --out ./work/col25.md --window 25

# 4) 建产物目录、清理大文件、校验图片引用
bash $S/assemble-notes.sh ./work ./视频总结/短名 "短名"
```

---

## 产物结构

```
视频总结/<短名>-<BV号>/
├── <标题>-视频总结.md      # 九节骨架：结论 → 主线 → 时间轴 → 数字 → 边界 → 存疑
├── images/01-内容.jpg …    # 10~15 张，1920 宽，命名带序号
└── frames_index.txt        # 帧与时间点对照，方便自己复核
```

音视频一律删除；转写稿与单帧保留（几 MB，便于二次修改）。

---

## 工作流（skill 内部）

```
probe 判有无字幕
   ├─ 有字幕 → yt-dlp 抓字幕，跳过 ASR
   └─ 无字幕 → transcribe.py（cuda/float16 → int8_float16 → cpu/int8 自动降级）
                  └─ 术语表替换 → 合并成每 25 秒一行
fetch-hd.sh：下载 ≤1080P → 抽帧（宽 1920）→ 4×4 拼图 → 两份索引 → 删源视频
读图两遍法：拼图定位（≤3 张）→ 关键段回读单帧（≤6 张）
写稿 → assemble-notes.sh 落盘 → 五项自检
```

关键设计约束都写在 `SKILL.md` 里，尤其是三条硬规则：

1. **抽帧宽度默认 1920**。640 宽的录屏帧认不出 UI 小字，等于白读。
2. **读图预算 9 次**（拼图 3 + 单帧 6）。超了就会退化成逐帧试错。
3. **长视频用 `MODE=interval`**。`scene` 模式在 `-frames:v` 上会按时间顺序截断，两小时的课只覆盖前一半。

---

## 目录

| 路径 | 作用 |
| --- | --- |
| `SKILL.md` | skill 定义：契约、流程、失败分支 |
| `scripts/fetch-hd.sh` | 高清下载 + 自动间隔抽帧 + 拼图 + 索引，自删源视频 |
| `scripts/transcribe.py` | GPU 自适应转写，自动套术语表，产逐句稿/合并稿/SRT |
| `scripts/merge-transcript.py` | 已有转写稿的后处理：按窗口合并 + 术语替换 |
| `scripts/assemble-notes.sh` | 建产物目录、搬索引、清理、校验引用 |
| `references/glossary.md` | ASR 系统性错词替换表（Git、数学建模、AI 工具等） |
| `references/presets.md` | talk / screen / board 三档抽帧参数 |
| `references/summary-template.md` | 正文九节骨架与配图规则 |

## 术语表

`references/glossary.md` 用 `错 => 对` 一行一条：

```
Gate Hub => GitHub
Gate => Git
Cloud Code => Claude Code
```

转写和合并脚本都会自动套用，长词优先。每做完一支视频，把新发现的系统性错词补进去——同一个 UP 主的系列视频收益最大。**画面里出现的字永远优先于替换表。**

## 已知限制

- 站方无字幕且音频很长时，ASR 仍是主要耗时；有 GPU 才谈得上"几分钟出稿"。
- `scene` 抽帧对空镜/转场密集的视频不友好（转场会吃掉配额），默认用 `interval`。
- 直播回放、需要登录的会员内容、地区限制视频，需要自备 `cookies.txt`（放到工作区 `cookies/` 目录即可被自动发现）。
- 纯口播视频的"有用信息"密度低，抽帧可以再稀一些。

## License

MIT
