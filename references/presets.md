# 三档抽取参数

先判类型，再选档。判断依据：`probe` 的标题 + 首张拼图（看是人在说话、屏幕录制，还是板书/PPT）。

| 档位 | 适用 | EVERY | WIDTH | MODE | MAXF | 图片预算 |
| --- | --- | --- | --- | --- | --- | --- |
| talk | 口播、访谈、单人对镜头、播客切片 | 30 | 1280 | interval | 48 | 6 |
| screen | 软件演示、录屏教程、代码/UI 讲解 | 15 | 1920 | scene | 64 | 10 |
| board | 板书、PPT 讲授、图表密集的课程 | 12 | 1600 | scene | 72 | 12 |

调用示例：

```bash
bash <skill>/scripts/fetch-hd.sh "URL" "WORK_DIR" 15 1920 scene
```

- `screen` 与 `board` 用 scene 检测，静止画面不会被重复抽，省一半读图次数。
- `talk` 用固定间隔，避免长时间无画面变化导致抽不到帧。
- 超过 40 分钟的视频：把 MAXF 提到 96，或先只读前 60% 的拼图，确认后半段有无信息密度再补。
- 分辨率低于 1280 宽度时脚本会告警：先用 `--cookies-from-browser` 或 `--cookies cookies.txt` 再取一次。

## 何时不用自建抽帧

插件 `video_material` 更快（自带转写、拼图、索引），但抽帧宽度固定 640，小字认不出。
折中路线：`video_material` 拿转写稿 + 判结构，只在需要认字的段落用 `fetch-hd.sh` 补高清帧。
