# 术语表：ASR 常错词 → 正确写法

格式：`错 => 对`，一行一条，`#` 开头是注释。转写脚本与合并脚本都会自动套用，长词优先匹配。

维护原则：
- 只放**系统性**错误（同一个词每次都被识别成同样几种写法），别把一次性口误也塞进来。
- 宁少勿多：替换错了比不替换更糟。拿不准就先不写，用「存疑」标注在正文里。
- 每做完一支视频，把新发现的错误补进来；同一个 UP 主的系列视频收益最大。

## 通用：AI 编程工具与产品

```
Gate Hub => GitHub
GateHub => GitHub
gothgate => --global
Gate => Git
Github => GitHub
Cloud Code => Claude Code
Codex => Codex
VS Code => VS Code
Vscode => VS Code
兜包 => 豆包
我八点 => 通义千问
拉tex => LaTeX
Latance => LaTeX
API K => API Key
Deep Sync => DeepSeek
```

## 数学建模（数维杯/国赛常见）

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
广义可加模型 => 广义可加模型
混和效应模型 => 混合效应模型
随机深林 => 随机森林
卡片机 => 卡方检验
```

## Git / 命令行（本仓库首支视频沉淀）

```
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

## 视频/剪辑类

```
分逼率 => 分辨率
真率 => 帧率
马率 => 码率
柔光 => 光流
```

## 怎么扩展

1. 转写完成后先扫一遍，找出「同一串字反复出现在同一语义位置」的，基本就是 ASR 系统性错法。
2. 加进上面的对应小节，用 `错 => 对` 形式。
3. 用回画面核对一次——**画面里出现的字优先于任何替换表**。
