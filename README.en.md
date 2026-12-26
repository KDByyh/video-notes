# video-notes

[简体中文](README.md) · [Read a sample](examples/home-network/开始阅读.md) · [Download the example vault](https://github.com/KDByyh/video-notes/raw/refs/heads/main/examples/home-network.zip) · [Documentation](docs/README.md)

Turn a video into illustrated Markdown notes with timestamps. Follow a concept across courses, compare explanations, and build a study plan from your collection.

**Linux development build [4.0.0rc4.dev1](docs/releases/RC4-DEV1.md) · Python 3.10+ · MIT.** This skill runs inside an agent such as Codex or DSH. Your agent reads selected frames and writes the notes. Local scripts handle subtitles, transcription, screenshots and indexing. The examples and detailed guides are in Chinese.

![One NAT card links two lessons and their timestamps in Obsidian](docs/images/nat-graph.png)

## Try it without installing anything

Why can your phone receive a website's reply while someone outside your home network cannot initiate a connection to your computer? Open the [NAT card](examples/home-network/NAT.md) to compare a networking lecture at 38:23 with a home router example at 02:07. Follow [port forwarding](examples/home-network/端口转发.md) to see what changes when a new connection comes from outside.

The downloadable folder contains two note excerpts, eight linked cards, a reading guide and a [study plan](examples/home-network/学习路线.md). Start with `开始阅读.md` in a Markdown reader or open the folder as an Obsidian vault. Timestamps link to the original videos on Bilibili. The download contains no footage or transcripts.

[Illustrated note](examples/illustrated/README.md) · [Nine-second walkthrough](docs/images/read-through.gif) · [Search and review](docs/images/nat-search.png) · [Anonymized graph of the larger collection](docs/images/library-graph.png)

## Install on Linux

You'll need Git, Bash 4.3+, Python 3.10+ with venv, FFmpeg and ffprobe. For illustrated notes, use an agent that can run commands and inspect images.

```bash
git clone https://github.com/KDByyh/video-notes.git
cd video-notes
bash setup.sh codex
```

For DSH, replace the last line with `bash setup.sh dsh`. The [installer](setup.sh) creates a separate Python environment, installs Pillow and PyYAML, runs five checks and installs the skill under `$CODEX_HOME/skills` or `$DSH_HOME/skills` (defaults to `~/.codex/skills` or `~/.dsh/skills`). It stops if the destination already exists. Keep the printed paths. See [installation and cleanup](docs/cli.md#从源码安装) or [offline setup and upgrades](INSTALL.md).

After `SELFTEST PASS` and `OK`, start a fresh agent session. Provide the printed SKILL.md and Python paths along with your request. Try a local recording and matching subtitles first.

> Use video-notes to summarize demo.mp4 now, using demo.srt in this folder. Write the notes in English. Show the settings and result of each key step with timestamps and screenshots. Flag anything you cannot verify.

Look in `视频总结/` in your working directory. Keep the Markdown and its relative image folder together. The library and Obsidian are optional.

## Add capabilities as needed

Paste the printed `SKILL=...` and `PYTHON=...` assignments into Bash before running these commands.

```bash
# Remote sources, including Bilibili
"$PYTHON" -m pip install -r "$SKILL/requirements-download.txt"
export VIDEO_NOTES_YTDLP="$(dirname "$PYTHON")/yt-dlp"
"$PYTHON" "$SKILL/scripts/downloader.py"

# Local speech recognition when subtitles are unavailable
"$PYTHON" -m pip install -r "$SKILL/requirements.txt"
```

Provide the same interpreter and downloader paths in the agent session. A bare link goes to the queue. Ask explicitly to summarize it now for immediate processing. CPU transcription works without an NVIDIA GPU. Windows and macOS have not completed device testing.

Use media you have permission to process. Downloading dependencies, remote media and models can require Internet access. Your agent may send text and selected frames to a model. Check its settings before processing private material. Browser submission and private transcript archiving are off by default.

[Report an issue](https://github.com/KDByyh/video-notes/issues) · [Development and testing](AGENTS.md) · [License](LICENSE)
