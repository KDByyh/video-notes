# 抽帧档位参数

先判类型，再选档。判断依据：`probe` 的标题 + 首张拼图（看是人在说话、屏幕录制，还是板书/PPT）。

| 档位 | 适用 | EVERY | WIDTH | MODE | MAXF | 图片预算 |
| --- | --- | --- | --- | --- | --- | --- |
| talk | 口播、访谈、单人对镜头、播客切片 | auto | 1280 | interval | 48 | 6 |
| screen | 软件演示、录屏教程、代码/UI 讲解 | 15 | 1920 | scene | 64 | 10 |
| board | 板书、PPT 讲授、图表密集的课程 | auto | 1920 | interval | 72 | 12 |
| **math-code** | 公式推导、数学/物理讲义、逐行代码演示 | 忽略 | 1920 | **stable** | 120~160 | 15 |

调用示例：

```bash
# 常规
bash <skill>/scripts/fetch-hd.sh "URL" WORK auto 1920 interval

# 数学 / 代码：稳定帧 + 高上限
MAXF=150 SETTLE=3 bash <skill>/scripts/fetch-hd.sh "URL" WORK auto 1920 stable
```

## 为什么 math-code 必须用 stable

`interval` 每 30~90 秒抽一帧，公式平均停留 5~20 秒——命中率低，而且抽中的往往是**推导写到一半**的画面。
`stable` 先用 `mpdecimate` 找出画面真正变化的时刻，再往后 `SETTLE` 秒取帧，拿到的才是"已经写完、定格"的版面。

可调参数：

| 变量 | 默认 | 作用 |
| --- | --- | --- |
| `SETTLE` | 3 | 变化点之后延迟多少秒取帧；板书慢就调到 5，快就 2 |
| `MAXF` | 48 | 帧上限；math-code 建议 120~160 |
| `MPHI` / `MPLO` / `MPFRAC` | 768 / 320 / 0.33 | mpdecimate 灵敏度；候选太少就调低，太多就调高 |

## 其它经验

- `screen` 用 scene 检测，静止画面不会被重复抽，省一半读图次数。
- `talk` 用固定间隔，避免长时间无画面变化导致抽不到帧。
- 超过 40 分钟的视频：把 MAXF 提到 96，或先只读前 60% 的拼图，确认后半段有无信息密度再补。
- 分辨率低于 1280 宽度时脚本会告警：先用 `--cookies-from-browser` 或 `--cookies cookies.txt` 再取一次。
- 帧数超过 16，靠拼图定位；**读图预算 ≤9 次**（拼图 ≤3 + 单帧 ≤6），不要逐帧试读。

## 何时不用自建抽帧

插件 `video_material` 更快（自带转写、拼图、索引），但抽帧宽度固定 640，小字认不出。
折中路线：`video_material` 拿转写稿 + 判结构，只在需要认字的段落用 `fetch-hd.sh` 补高清帧。
