# 术语表：ASR 常错词 → 正确写法

格式：`错 => 对`，一行一条，`## 二级标题` 分节，`#` 开头是注释。

- **全量套用**（默认）：所有节都生效。
- **按领域套用**：`--domain 数学` 只取「通用」节 + 标题含「数学」的节。换学科时不用重写整表，也避免数学课被 Git 的词表误伤。

维护原则：
- 只放**系统性**错误（同一个词每次都被识别成同样几种写法），别把一次性口误也塞进来。
- 宁少勿多：替换错了比不替换更糟。拿不准就先不写，用「存疑」标注在正文里。
- 每做完一支视频，把新发现的错误补进来；同一个 UP 主的系列视频收益最大。

## 通用（所有领域都套，含产品名）

```
API K => API Key
拉tex => LaTeX
Latance => LaTeX
Gate Hub => GitHub
GateHub => GitHub
Github => GitHub
Cloud Code => Claude Code
Vscode => VS Code
兜包 => 豆包
我八点 => 通义千问
Deep Sync => DeepSeek
Deep seak => DeepSeek
```

## 数学建模

```
赛听分析 => 赛题分析
赛题威胁 => 赛题分析
求检 => 求解
模型求检 => 模型求解
毛泥检验 => 模型检验
灵瑞度 => 灵敏度
狠通性 => 稳健性
领米都 => 灵敏度
伙食检验 => 稳健性检验
永微划 => 永续优化
数据积动 => 数据驱动
混和效应模型 => 混合效应模型
随机深林 => 随机森林
卡片机 => 卡方检验
```

## Git 与命令行

```
gothgate => --global
Gate => Git
Gate Bash => Git Bash
Gate status => git status
Gate add => git add
Gate commit => git commit
Gate init => git init
Gate log => git log
Gate merge => git merge
Gate push => git push
Gate clone => git clone
Gate revert => git revert
Gate restore => git restore
Gate stash => git stash
Gate switch => git switch
Gate rebase => git rebase
Gate worktree => git worktree
get add => git add
get commit => git commit
get status => git status
get push => git push
get clone => git clone
get restore => git restore
get stash => git stash
gave merge => git merge
gate add => git add
gate commit => git commit
commit 的 id => commit id
commade => commit
```

## 视频与剪辑

```
分逼率 => 分辨率
真率 => 帧率
马率 => 码率
柔光 => 光流
```

## 怎么扩展

1. 转写完成后先扫一遍，找出「同一串字反复出现在同一语义位置」的，基本就是 ASR 系统性错法。
2. 加进对应小节，用 `错 => 对` 形式；新学科就新开一节，标题里带学科关键词（`--domain` 按关键词匹配）。
3. 用回画面核对一次——**画面里出现的字优先于任何替换表**。
4. 术语密集的视频再加一条前导提示（只放专名、≤60 字）：

   ```bash
   python scripts/transcribe.py a.m4a --out . --lang zh --domain 数学 \
     --initial-prompt "考研线性代数：伴随矩阵 特征值 秩"
   ```
