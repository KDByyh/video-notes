#!/usr/bin/env bash
# selftest.sh —— 30 秒自证：这套校验器真的能抓到坏产物，而不是永远打印 PASS
#
# 做五件事：
#   1) 缺图的笔记 → check-notes 必须 FAIL（退出码 1）
#   2) 合格的笔记 → check-notes 必须 PASS（退出码 0）
#   3) 图注时间与帧索引不符 → 必须给 WARN
#   4) 语法错的代码块 → verify-code 必须 FAIL
#   5) 队列在任意工作区都指向同一份 → queue.py 在别的 cwd 也能读到自己入的队
set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
source "$HERE/runtime.sh"
# 输出重定向到文件时，Windows 上 python 默认按 GBK 编码写，grep 的中文就匹配不上
export PYTHONIOENCODING=utf-8
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
fail=0

say() { printf '%s\n' "$*"; }

# 造三张 1920 宽的测试图 + 一份帧索引
mkdir -p "$TMP/images"
for i in 1 2 3; do
  ffmpeg -hide_banner -loglevel error -y -f lavfi -i "testsrc=size=1920x1080:rate=1:duration=1" \
    -frames:v 1 "$TMP/images/0$i-00-00-0$i-测试$i.jpg" 2>/dev/null \
    || { say "FAIL：缺 ffmpeg 或无法造测试图"; exit 2; }
done
cat > "$TMP/frames_index.txt" <<'EOF'
# frames: width=1920 mode=interval count=3
# time = video-relative mm:ss (+ exact seconds)
f_00001.jpg	00:00	0.0
f_00002.jpg	00:01	1.0
f_00003.jpg	00:02	2.0
f_00004.jpg	00:03	3.0
EOF

good="$TMP/good.md"
cat > "$good" <<'EOF'
# 自检样本

## 一、结论

内容。

![图1](images/01-00-00-01-测试1.jpg)
*00:01 测试（1080P）*

## 二、细节

![图2](images/02-00-00-02-测试2.jpg)
*00:02 测试（1080P）*

![图3](images/03-00-00-03-测试3.jpg)
*00:03 测试（1080P）*

## 三、存疑

- 无
EOF

# 1) 合格样本
if "$PY" "$HERE/check-notes.py" "$good" --work "$TMP" --min-img 3 --max-img 3 >"$TMP/o1" 2>&1 && ! grep -q WARN "$TMP/o1"; then
  say "PASS 1/5 合格样本被判 PASS"
else
  say "FAIL 1/5 合格样本被判 FAIL："; sed 's/^/    /' "$TMP/o1"; fail=1
fi

# 2) 缺图
bad="$TMP/bad.md"
sed 's#images/02-00-00-02-测试2.jpg#images/02-00-00-09-不存在.jpg#' "$good" > "$bad"
"$PY" "$HERE/check-notes.py" "$bad" --work "$TMP" --min-img 3 --max-img 3 >"$TMP/o2" 2>&1
if [ $? -eq 1 ] && grep -q "图片缺失" "$TMP/o2"; then
  say "PASS 2/5 缺图被抓到（退出码 1）"
else
  say "FAIL 2/5 缺图没被抓到："; sed 's/^/    /' "$TMP/o2"; fail=1
fi

# 3) 图注时间不在索引里 → WARN
off="$TMP/off.md"
sed 's#\*00:02 测试（1080P）\*#*09:59 测试（1080P）*#' "$good" > "$off"
"$PY" "$HERE/check-notes.py" "$off" --work "$TMP" --min-img 3 --max-img 3 >"$TMP/o3" 2>&1
if [ $? -eq 0 ] && grep -q "\[WARN\] 图注时间不在帧索引内" "$TMP/o3"; then
  say "PASS 3/5 图注时间错位给出 WARN"
else
  say "FAIL 3/5 图注时间错位没提示："; sed 's/^/    /' "$TMP/o3"; fail=1
fi

# 4) 坏代码块
code="$TMP/code.md"
cat > "$code" <<'EOF'
```python
def f(:
    pass
```
EOF
"$PY" "$HERE/verify-code.py" "$code" >"$TMP/o4" 2>&1
if [ $? -eq 1 ] && grep -Eq "python +FAIL +SyntaxError" "$TMP/o4"; then
  say "PASS 4/5 抓到 Python 语法错误"
else
  cat "$TMP/o4"; fail=1
fi

# 5) 队列与工作区解耦：入队后换个目录照样读得到，fail 之后不再算 pending
qdata="$TMP/qdata"
(
  cd "$TMP" || exit 1
  VIDEO_NOTES_QUEUE_DIR="$qdata" "$PY" "$HERE/queue.py" add \
    "https://www.bilibili.com/video/BV1TEST00001" --title "自检样本" >"$TMP/o5a" 2>&1
)
qlist=$( cd / && VIDEO_NOTES_QUEUE_DIR="$qdata" "$PY" "$HERE/queue.py" list 2>&1 )
qpath=$( cd / && VIDEO_NOTES_QUEUE_DIR="$qdata" "$PY" "$HERE/queue.py" path 2>&1 )
( cd / && VIDEO_NOTES_QUEUE_DIR="$qdata" "$PY" "$HERE/queue.py" fail 1 --note offline >/dev/null 2>&1 )
qafter=$( cd / && VIDEO_NOTES_QUEUE_DIR="$qdata" "$PY" "$HERE/queue.py" list 2>&1 )
if printf '%s' "$qlist" | grep -q "BV1TEST00001" \
   && printf '%s' "$qpath" | grep -q "qdata" \
   && printf '%s' "$qafter" | grep -q "没有待处理"; then
  say "PASS 5/5 队列跨工作区可读（换个 cwd 仍指向同一份）"
else
  say "FAIL 5/5 队列没跨工作区通："
  printf '%s\n%s\n%s\n' "$qlist" "$qpath" "$qafter" | sed 's/^/    /' | head -20
  fail=1
fi

[ "$fail" = "0" ] && say "SELFTEST PASS" || say "SELFTEST FAIL"
exit "$fail"
