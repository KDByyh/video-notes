# video-notes 项目交接入口

更新于 2026-12-26 · **4.0.0rc4.dev0 知识卡片开发版，未正式发布** · Linux 试用安装仍为 RC3，冻结基线 `3f4f9a2`

**RC4 第三阶段（2026-12-26）**　47 个独立 DSH 会话完成。OpenCode Go deepseek-v4.1-flash low 共 645,702 Token。47 篇、75 图、271 条证据和 67 条待确认关系。隔离副本 83 篇、120 卡、199 条主出处。保留 98 对关联和 16 步路线。正式两库 662 个文件、上轮副本 683 个文件指纹一致。见仓库外 `../视频总结/RC4-阶段三/验收报告.md`、预检47.json、逐片成本.csv、verify.log。

**RC4 第二阶段（2026-12-25）**　复用四篇低推理正文，在副本试建 8 张卡，补 2 张旧卡，新增 12 条主出处、1 条补充片段及 7 对候选关联。BERT 掩码预测从 12:47 调到 13:27。原始 24 条证据加 3 条复核补证，从中选 13 条核实摘录。新增[按转写核对证据](references/handoff.md#选取前核对证据原话)，语义仍由人判断。副本 36 篇、111 卡、187 条主出处、98 对关联，14 个原词待核对。手改保护、路线、重复执行和独立安装复验通过。正式两库 662 个文件指纹一致，未同步。见仓库外 `../视频总结/RC4-阶段二/验收报告.md`、最终核对.json、验证.log、final.log、final-selftest.log。

**RC4 第一阶段 B（2026-12-25）**　复用四片，固定转写和提示，OpenCode Go deepseek-v4.1-flash 每片每档各一次。默认、低推理、关闭推理依次消耗 130,116、117,449、83,606 Token。正文覆盖 36、37、36 分（满分 40），30 秒内证据命中 24、23、17 条（各 24），原始结构交接通过 3、4、3 篇（各 4）。低推理省 9.7%，关闭省 35.7% 但两篇长课各仅命中一半证据。单轮结果供选档参考，未改默认，未入库。仓库外见 `../视频总结/RC4-阶段一B/对照报告.md`、三档对读.html、逐项评分.json 和分组统计.json。

**RC4 第一阶段（2026-12-24）**　新增 [DSH 原生交接与用量统计](references/handoff.md)。OpenCode Go 的 deepseek-v4.1-flash 四条公开样片共 159.2 分钟。单轮从转写到草稿和候选证据共 144,079 Token，每小时原片约 54,304。未计 Codex 读图、编辑与工具开销，非账单。前两篇与后两篇提示和推理设置不同。原始交接 3/4 直接通过，一处证据类别错误核对后另存。只读复验四篇、34 个概念、62 条证据、43 条关系提案、2 个跨领域同名提示。未入库。证据见仓库外 `../视频总结/RC4-阶段一/验收报告.md`、成本统计.json、批次预检.json、final-regression.log 与 final-selftest.log。开发包 73 项，独立安装核验通过。语法检查、223 项回归（含 90 秒合成片）与自检 5 项通过。冻结 RC3 不变。

**双领域正式同步（2026-12-24）**　用户确认验收范围后已备份、同步并删除两份验收副本。32 篇视频，103 张卡、175 条主出处、91 对关系，105 个原词已归档。保留原 16 步路线及图谱颜色，独立导读和数学、人工智能两条路线另行维护。146 页可达，1,173 个本地引用可解析，复查无缺口。未实测 Obsidian 界面。

**第三阶段 C（2026-12-24）**　开发版支持已入库原稿复核、带来源的卡片综合说明、条件和易混点、同片多个折叠片段。001 批 27 篇在临时副本试验，给四张已有卡补证并试建秩卡，满秩作为条件保留原词。没有更新正式库。见仓库外 `../视频总结/阶段三C-卡片复核/五张卡片.md`。独立安装、210 项回归及 5 项自检通过。

**001 同步（2026-12-24）**　按用户指示备份后将预览范围同步至原库。共 32 篇、45 张卡、78 条出处、12 对关系。旧卡与路线保留，重复来源映射 2 组。正式阅读库与预览 223 个内容文件一致，509 个本地引用可解析。预览库已删除。原库保留图谱分组，补上两张入口页的颜色。规则覆盖 85 页，未在界面实测。

**第三阶段 A、B（2026-12-24）**　上线开发版批次预检、候选证据归并和显式选取。回归 207 项、自检 5 项及独立安装校验通过。DSH 001 的 27 篇在两套隔离副本验收，原 41 张卡、11 对关联及路线不变。试选 4 张新卡，14 条出处、1 对新关联，另有 105 个原词未确认。两轮复跑零变更。证据在仓库外 `../视频总结/阶段三AB-001验收/验收报告.md`，公开回归见 tests/test_batch_review.py。未更新正式库。

**第二阶段（2026-12-24）**　已接入[卡片缺口检查和增量合并](references/obsidian.md#已有卡片库的增量更新)。在隔离副本中从四篇回放到五篇，检出 4 张缺卡、8 张旧卡缺出处。合并后 41 张卡、64 条出处、11 对关联与原数据一致，保留 16 个学习问题。两处模拟手改保留，复跑零新增、零更新。原库只读检查无缺口。实测脚本在本机任务目录 trial.py，公开回归见 tests/test_cards.py。本机阅读库入口已备份并接入开发版，未替换独立 RC3。

**第一阶段试写（2026-12-24）**　快速档补关键转折，标准档按理解缺口就地补充。五篇原片同档修订与离线对照见仓库外的 `../视频总结/新版对照-20261224/`。独立安装校验、196 项回归、5 项自检通过，用户已确认采用这五篇的详略，未指定深度时默认使用快速档。两库备份后完成五篇更新，保留原笔记标识、41 张知识卡片和已有关系。索引与导出复查均无差异。未替换冻结版。

**下一项**　审阅第三阶段关系提议、未确认原词与数字定位告警。AI 片的 58 项口径待确认。未获用户确认前不写正式库、不更新关系或同步，不重复调用 47 片。浏览器投递保持关闭。

Linux 首次安装可用 [setup.sh](setup.sh)。首页已采用[家庭网络示例](examples/home-network/开始阅读.md)。文档入口见 [使用与开发索引](docs/README.md)。

## 新对话直接发送

> 接手 video-notes v4.0。先读仓库 AGENTS.md、PROJECT-STATUS.md、docs/design/DECISIONS.md 和 docs/design/V4-PLAN.md。核对 Git 与现有实现，按最新任务和本页下一项推进，暂缓项不自动重启。保持九次读图与默认选帧，暂停 B6.3 实验。每批更新进度、验收证据与 CHANGELOG。未测明确标记，遇阻继续独立工作，不改旧实验原件。

1. 共享工作区下先进入 `video-notes/`。读[仓库规则](AGENTS.md)、[长期决策](docs/design/DECISIONS.md)、[当前主计划](docs/design/V4-PLAN.md)。背景按需读 [PRD](docs/design/PRD.md) 与 [ARCHITECTURE](docs/design/ARCHITECTURE.md)。用户最新指令优先。开发会话不需要加载全部媒体、原稿或历史计划。
2. 运行 `git status -sb`、`git log -5 --oneline`，检查未提交文件和当前进度。若实际代码已领先，复验后更新本页，不重复开发。先执行当前工作包的专项测试，再按 AGENTS 全量回归。
3. 5a 已完成[短入口](SKILL.md)与[运行引用测试](tests/test_entrypoint.py)。5b 测试已改为从 ZIP 安装，后续沿用。保留 1c 内容核对、默认选帧、九读与 B6.3 冻结状态。

## 当前执行清单

| 顺序 | 状态 | 首要产物与验收依据 |
| --- | --- | --- |
| RC4 第三阶段 | 实片与副本复验完成 | 47 个来源，双向引用、手改冲突、旧预览、重复合并和路线保护通过，待用户审核 |
| V4.1 / 1a | 已完成 | 逐图校验、发布重试与队列回归通过，见 `a9a5f15` |
| V4.1 / 1b | 已完成 | 图片路径、时间边界与缺图回取通过，见最近记录 |
| V4.1 / 1c | 已完成 | 字段核对、纯文字发布与失败恢复见最近记录 |
| V4.2 / 2a | 已完成 | 来源、文件头、旧稿映射与修订，见最近记录 |
| V4.2 / 2b | 已完成 | 来源查重、中文检索、发布后入库、可重建索引，见最近记录 |
| V4.2 / 2c | 已完成 | 独立学习记录、人工批注、状态汇总，见最近记录 |
| V4.3 / 3a | 已完成 | 领域隔离、概念别名、相对链接、手改保护，见最近记录 |
| V4.3 / 3b | Linux GUI 通过 | 新旧测试库、关系图、原文图片、退出与手改保护已验 |
| V4.4 / 4a | 已完成 | 按篇候选、单章分页与私有证据核对，见最近记录 |
| V4.4 / 4b | 已完成 | 跨片比较、收藏路线与显式保存，见最近记录 |
| V4.5 / 5a | 已完成 | 短入口、运行引用、跨工作区与隔离试用，见最近记录 |
| V4.5 / 5b | RC3 已冻结，Linux 试用中，实机与真人暂缓 | [试用](docs/releases/RC3-TRIAL.md) · [安全整改](docs/releases/V4.5-SECURITY.md) · [审计与交付](docs/releases/V4.5-CLOSE.md) · [跨平台与试读准备](docs/releases/V4.5-READY.md) · [环境补验](docs/releases/V4.5-ENV.md) · [RC1 实片、成本和范围](docs/releases/V4.5-RC1.md) · [隔离迁移](docs/releases/V4.5-ACCEPTANCE.md) |
| 开源上手体验 | 已完成 | [双语入口](README.en.md)、源码安装、自制图文示例及脱敏演示，见最近记录 |
| 真实案例展示 | 已完成 | README 家庭网络案例、示例 ZIP 和两张 Obsidian 截图 |
| 开源文档整理 | 已完成 | [首页](README.md)与[分类索引](docs/README.md)，示例检索与回归见最近记录 |

## 已冻结的工作与风险

- [B6.3 §11](docs/research/B6.3-RESULT-FRAMES.md) 首片已完成，两组图证各 4/5、图文完整均 0/5。逐图记录缺失、空格路径、候选时间偏差和正文漏项进入 V4.1。原型保持实验状态，备用片继续封存。旧文档的第二片或单因素盲测建议已被本页取代。
- Excel 第三版保留作呈现参照。真人试读、Excel 实操、跨平台和学习收益均不能按已通过处理。知识库建设不再等待研究验收。未实施的计划接口不能作为现有命令写入用户指引。

### 环境与材料

- 此机器仓库为 `/run/media/evan-yue/Data/exploitation/skill-video-notes/video-notes`。命令均从仓库根目录运行。资料在相邻 `../视频总结/`，普通 Git 克隆不会包含。新机器缺少资料时仍可运行合成测试。
- 已核对 Linux、Python 3.14.4、Pillow 12.1.1、FFmpeg/ffprobe 8.0.1。用 `python3 scripts/downloader.py` 实测选中项目 `.venv/bin/yt-dlp` 2026.10.26。PATH 的 2026.03.17 与项目不符。系统 Python 与项目虚拟环境未发现 faster-whisper，项目虚拟环境也缺 PyAV。独立临时环境已验证 CPU 和 CUDA tiny，版本见[环境补验](docs/releases/V4.5-ENV.md)。合成测试不依赖 ASR。需要新转写时按 [依赖](requirements.txt) 配置兼容环境并记录实际版本。
- 首片原件在 ../视频总结/B6.3-结果帧/OpenRefine-books/01/shared/source.webm。首片 CPU 转写使用独立临时环境，版本见实施记录 §10。不得把历史下载记录视为当前文件或新授权。不要要求用户提供账号密码。缺原片时不把截图序列冒充连续解码测试。
- 本地提交与远端可能不同。交接时用 `git status -sb` 和 `git log --oneline @{u}..HEAD` 核对。自动审批曾因未明确授权外部仓库 main 写入而拒绝推送。保留本地提交，获准后再同步，勿绕过审批。

### 资料索引（相对 `../视频总结/`）

| 路径 | 用途 |
| --- | --- |
| `B5-B6验证汇总.md`、`B5-B6归档.sha256` | 汇总、实验边界与归档完整性 |
| `B5高清标杆/高清修订版/index.md`、`B5高清标杆/评测/制作成本.md` | 用户认可的呈现方式与 32 次制作成本 |
| `B6.1-Excel/证据差异.md`、`B6.2-Inkscape/评测.md` | 锁稿评分与失败类型 |
| `B6-局部对照/{原时刻,后移4秒}/{a,b}.png` | 两处已知裁切对照。可检查字段，不能验证连续选帧算法 |
| `B6.3-结果帧/<样本>/<轮次>/` | 历史实验只读。OpenRefine-books/01 下的首片对照.md 和 evaluation/cost.md 可用于开发排查 |

## 每次交接如何更新

完成一项、发现阻塞或切换方向时，在同一批修改内更新日期、进度表、首个未完成项和下方最近记录。用已存在的提交或文件路径定位证据，不预填即将创建的提交号。长期规则发生变化才更新 [DECISIONS.md](docs/design/DECISIONS.md)，历史变动追加到 CHANGELOG。保留原始失败记录。

### 开源上手体验

**2026-12-22**　新增 Linux 源码安装与 [保护测试](tests/test_setup.py)。分别用临时 CODEX_HOME（含空格）、DSH_HOME 和 XDG_DATA_HOME 试装，Pillow 13.0.0、PyYAML 6.0.5，自检与 package.py verify 通过。重复安装拒绝，旧目标可校验。脚本仅在源码克隆使用，未改运行包。GitHub 简介和 9 个 Topics 已更新。

试用阅读库 5 篇、41 张卡、3 个领域、16 步路线。仅以 52 个标题与内部链接重建隔离图谱，截图见 docs/images/library-graph.png。演示 GIF 由公开示例的三个阅读页面组成。图文例用自制 12 秒短片，核对第 6 秒与原始 SVG。无第三方视频画面。中文、英文入口共用示例，临时库搜索 NAT 命中两篇。语法、196 项测试（含 90 秒合成片）、自检 5/5 均通过。未测新会话自动调用、转写、在线取材、跨平台与学习收益。下一项仍为指定视频增量验证。

### 家庭网络示例

**2026-12-22**　从试用阅读库选编两篇视频笔记、八张卡片、路线和入口。隔离 Obsidian 截图见 docs/images，未采集原桌面。仅展示示例副本，未验完整用户库增量导出。README 临时库检索 NAT 命中 02:07 与 38:23。ZIP 仅含与目录一致的 12 篇 Markdown，均从入口可达。12 个原片链接时间参数与标注一致，未在线复播。语法检查、194 项回归（含 90 秒合成片）、自检 5/5 通过，无跳过。下一项仍为指定视频增量验证。

### 开源文档整理

**2026-12-22**　根目录保留用户与交接入口。设计、验收和历史实验共 26 份文档分目录归档。按 README 从临时库检索 A17，返回 check 和 join 各一章。核对仓内 Markdown 相对链接与标题锚点，排除行内和围栏代码示例。按 AGENTS 执行语法检查、全量 194 项（含 90 秒合成片）及 SELFTEST 5/5，均通过，无跳过。未重测在线下载、转写、GUI 与跨平台。下一项仍为用户选片后的增量验证。未发布，未推送。

### 首批试用与知识卡片

**2026-12-22**　三篇实际笔记经用户确认后进入独立阅读库。平铺三篇原文副本，分离五张图，33 张卡片、三张领域概览和一条七步路线。确认七对卡片双向链接，42 个 Markdown 页面均可从使用说明到达，216 个本地链接通过，导出复查无差异。证据在试用工作区 .check-cards.py、源库 .video-notes/cards.json 与阅读库 .video-notes-export.json，均仅本地保存。内容由助手编写，导出器不推断关系。专项见 tests/test_cards.py，首次全量仅旧包清单数量不匹配，核对开发版 70 个运行文件并更新摘要后全量 194 项通过，SELFTEST PASS。未发布新包，未实测本次 GUI。

**历史记录（2026-12-20 · RC3 冻结与本地试用）** 本地标签 `trial-linux-4.0.0rc3` 指向 `3f4f9a2`。试用根 `../视频总结/V4.5-验收/RC3-Linux试用/`，skill 为独立安装，工作区、queue 和反馈目录在首次实际试用前为空。演练/freeze.json 记录原包核验，演练/run.log 记录安装自检、隔离队列一条待办、示例库两篇检索和收藏回读。演练/regression.log 全量 191 项通过（66.712 秒，无跳过），仓库 SELFTEST PASS。仅示例演练，实际任务与反馈均为零。未推送标签或提交。

**历史记录（2026-12-20 · 5b RC3 最终复审）** [交付与复验步骤](docs/releases/V4.5-SECURITY.md)。最终目录 `../视频总结/V4.5-验收/5b-rc3-final/交付/`。原包字节不变，更新限制说明及校验清单。RC1、RC2 各自升级到 RC3 再回退通过。安全专项 10 项、全量 191 项、两处自检通过。旧令牌不自动轮换，回退后旧服务保持关闭。未推送，待同步范围由 `git log --oneline @{u}..HEAD` 确认。

**历史记录（2026-12-20 · 5b RC3 安全整改）** [验收报告](docs/releases/V4.5-SECURITY.md)。交付目录 `../视频总结/V4.5-验收/5b-security/交付/`。健康接口仅返回存活，来源严格匹配，Windows 启动器改前台。189 项、独立自检和 Linux 回环验证通过。升级需单独停止旧进程，旧 RC2 保留作历史核对。待推范围以 `git log --oneline @{u}..HEAD` 为准。

**历史记录（2026-12-20 · 5b RC2 收尾）** [审计报告](docs/releases/V4.5-CLOSE.md)。交付目录 `../视频总结/V4.5-验收/5b-close/交付/`，只含 RC2 原包、限制说明和 SHA256SUMS。原包五成员与源码重建一致。最小依赖、30 选 3、三篇实片复核和全量 181 项、SELFTEST 通过。外部写入未授权，保留本地提交。

**历史记录（2026-12-20 · 5b RC2 剩余验收）** [报告](docs/releases/V4.5-READY.md)及[复验单](docs/releases/RC2-PLATFORM.md)。证据根 `../视频总结/V4.5-验收/5b-ready/`。Linux 两个 Python 版本，tmpfs、ntfs3 共三次通过。全量 176 项和 SELFTEST PASS。试读分阶段备妥，七份工作簿只读核对通过。Windows、macOS、桌面 Excel 与真人均未测。RC2 原包不变。

**历史记录（2026-12-20 · 5b 环境补验）** [RC2 报告](docs/releases/V4.5-ENV.md)。证据与独立包在 `../视频总结/V4.5-验收/5b-env/`。两版 Codex 和 DSH 技能发现通过。RC1 在 Obsidian 1.15.1 两库验证图谱与跳转。修正 Linux CUDA 成功却预告 CPU 的日志后，RC2 显式和自动选卡、无卡回退均通过。全量 175 项及独立包 SELFTEST PASS。跨平台仅完成归档静态检查。

**历史记录（2026-12-20 · 5b 发布候选补验）** [RC1 报告](docs/releases/V4.5-RC1.md)。证据根 `../视频总结/V4.5-验收/5b-real/`，独立包 video-notes-4.0.0rc1.zip，成品 library/Videos/，长片 long/抽查.md，逐篇 audit.json。Linux 全量 173 项与 SELFTEST PASS。修复 SRT 空时段、音频封面和同秒多帧计数。三篇均通过最终包来源、成品、索引与重试核对。公网使用官方直链，未泛化到任意平台。当前本地提交待同步，以 `git log --oneline @{u}..HEAD` 为准。

**历史记录（2026-12-20 · V4.5 / 5b）** [安装器](package.py) 和 [安装说明](INSTALL.md) 已完成。证据 `../视频总结/V4.5-验收/5b-1220/`，交付包 video-notes-4.0.0.dev5.zip。全量 170 项和 SELFTEST PASS，最小环境复验通过。30 选 3、迁移、回退和解除管理已验。真实首片 90 秒本地抽帧和独立临时环境 CPU tiny 转写通过，公网、CUDA、跨平台、GUI、真人及其他缺口见报告。未获远端推送授权，待推范围以 `git log --oneline @{u}..HEAD` 为准。

**上次记录（2026-12-19 · V4.5 / 5a）** [SKILL](SKILL.md) 从 281 行收至 40 行。裸链接只投递，明确总结直接制作，批次逐项认领。按需进入[队列](references/queue.md)、[单篇制作](references/production.md)、[字幕与转写](references/speech.md)及知识库分支。独立 Bash 会话共用 runtime.sh，工作目录与技能目录分离。零图计划无图无图注时不再误报缺帧，仍保留画面未核实与原目标判断。

- 证据 `../视频总结/V4.5-验收/5a-rSmZXaBC/`。独立验证/学员 工作区 内分集 p2 保持 pending，合成访谈 SRT 另行发布。最终隔离副本无开发文档，quick_validate 通过。verify.py 和 checks.json 记录 21 页 62 个本地引用、16 个文件复验前后摘要一致。首次失败见 [CHANGELOG](CHANGELOG.md)。
- regression.log 中 entrypoint / queue / publish / quality / library / followup / synthesis / learning / obsidian 分别通过 8 / 6 / 9 / 7 / 11 / 18 / 19 / 12 / 10 项。按 AGENTS 完成语法检查、全量 165 项（含 90 秒合成片）与 SELFTEST 5/5，无跳过。下载器仅预检 2026.10.26。
- 本批在 Linux 直接指定隔离副本入口，未验证宿主自动发现、正式安装或更新卸载、真实在线片源、新 ASR、GPU、跨平台、Obsidian GUI 与真人效果。未改全局技能或真实队列。远端 main 未获授权，保留本地提交。

**上批记录（2026-12-19 · V4.4 / 4b）** [比较](scripts/comparison.py)、[路线](scripts/study_route.py)和[专项测试](tests/test_synthesis.py)已接入。compare 核对宿主结论的片段引用和覆盖范围，语义由宿主判断。route 默认只读，仅 --save 新建 Learning/Routes 下的私人快照。未读完且未收藏的前置课、缺失、多候选和循环均保留待核对。

- 本地证据 `../视频总结/V4.4-验收/4b-LHQCb1iP/verified/`。check.py、checks.json、三篇对比.md、对比.json 及 迁移后的库/Learning/Routes/合并练习.md。三篇合成稿有五类主张，保留左连接与内连接的矛盾。10 个已有文件摘要不变，保存只新增路线。迁移后禁用 FTS 重建，比较和路线一致，三个相对链接可达。首次缺索引记录见 [CHANGELOG](CHANGELOG.md)。
- regression.log 中 synthesis / followup / library / learning / navigation / obsidian / metadata / publish / queue 分别通过 19 / 18 / 11 / 12 / 14 / 10 / 8 / 9 / 6 项。按 AGENTS 语法检查、全量 157 项（含 90 秒合成片）与 SELFTEST 5/5 通过，无跳过。
- 未测真实用户库、真实跨片学习效果、大规模、跨平台、GUI、在线下载或新 ASR。模型、选帧、九读及 B6.3 不变。远端 main 未获授权，保留本地提交。

**上批记录（2026-12-19 · V4.4 / 4a）** [按篇检索与追问](references/followup.md)、[脚本](scripts/followup.py)和[专项测试](tests/test_followup.py)已接入。search --per-note 每篇优先一处正文命中。followup 精确选章并验证当前原稿，默认不读转写。仅传 --archive 和 --range 后取相交片段，来源或分集冲突不返回转写。

- 本地证据 `../视频总结/V4.4-验收/4a-mBihgCGH/final/`。regression.log 为最终回归。check.py、checks.json 和同名场景 JSON 记录三篇合成笔记、两个领域、同名章节及模拟原片失效。13 个文件摘要不变。冲突.json 保留笔记的左连接和字幕的内连接，分集.json 返回空转写。复验入口与初次失败见 [CHANGELOG](CHANGELOG.md)。
- followup / reading / library / learning / navigation / obsidian / metadata / publish / queue 分别通过 18 / 2 / 11 / 12 / 14 / 10 / 8 / 9 / 6 项。按 AGENTS 语法检查、全量 138 项（含 90 秒合成片）和 SELFTEST 5/5 通过，无跳过。
- 时间窗由调用方依据原文指定，语义分歧由宿主核对，原片可用性不联网探测。未测真实用户库、在线下载、新 ASR、跨平台、GUI 或真人追问效果。模型、选帧、九读及 B6.3 不变。远端 main 未获授权，保留本地提交。

**上批记录（2026-12-19 · V4.3 / 3b）** [导出适配器](scripts/obsidian.py)、[专项测试](tests/test_obsidian.py)、[原创示例](examples/obsidian/Vault)和[新旧库指南](references/obsidian.md)已交付。obsidian 默认预览，--apply 需要本次 token，--detach 仅解除清单管理。源端删除不自动删除副本。逐文件替换，中断后先复核差异。

- 本地证据 `../视频总结/V4.3-验收/3b-bcElizmr/final/` 内 regression.log、check.py、checks.json 和两套预览、应用、重复、退出 JSON。新库及带手改稿和设置的合成已有库退出后各 8 页、37 个链接与图片引用全部可达。两份原稿、图片、学习记录、已有设置与手改文件摘要不变。
- obsidian / navigation / library / learning / metadata / publish / queue 分别通过 10 / 14 / 11 / 12 / 8 / 9 / 6 项。按 AGENTS 完成语法检查、全量 120 项（含 90 秒合成片）和 SELFTEST 5/5，无跳过。初测见 [CHANGELOG](CHANGELOG.md)。
- Obsidian 已安装，xdpyinfo 无法连接显示，GUI 配色、深度和跳转未测。未测真实用户库、大规模、跨平台、在线下载、ASR 和真人效果。选帧、九读与 B6.3 不变。远端 main 未获授权，保留本地提交。

**上批记录（2026-12-19 · V4.3 / 3a）** [关系规则](scripts/relations.py)、[导航与专项测试](tests/test_navigation.py)已接入。旧索引先 scan --dry-run，index 自动升级到结构版本 2。navigate 默认预览，--apply 增量写入 Navigation，保护手改页。navigation / library / learning / metadata / publish / queue 分别通过 14 / 11 / 12 / 8 / 9 / 6 项。按 AGENTS 语法检查、全量 110 项（含 90 秒合成片）与 SELFTEST 5/5 通过，无跳过。

- 证据目录 `../视频总结/V4.3-验收/3a-Ac5Xjr1a/`。regression.log 为最终回归。迁移后/Navigation/index.md 为三篇合成稿导航。checks.json 记录 markdown-it-py 3.0.0 按 CommonMark 解析 10 页 55 个相对链接，全部指向库内现存文件。三份原稿和一份学习记录摘要不变。left、right 相互命中，other 无跨领域误连。rerun.json 无新增、更新或删除。首次失败见 [CHANGELOG](CHANGELOG.md)。
- 只有配置明确确认的概念才生成概念页。生成逐页原子写入，中断后重新预览。未测真实用户库、大规模、跨平台、Obsidian GUI、在线下载、ASR 及真人学习效果。默认选帧、九读和 B6.3 不变。远端 main 未获授权，本地提交待同步。

**上批记录（2026-12-19 · V4.2 / 2c）** [学习记录与统计](references/library.md#学习记录与统计)及[专项测试](tests/test_learning.py)覆盖状态回退、收藏、显式阅读时间、个人批注、问题、指纹冲突及队列隔离。learning / library / metadata / publish / queue 分别通过 12 / 11 / 8 / 9 / 6 项。按 AGENTS 完成语法检查、全量 96 项（含 90 秒合成片）与 SELFTEST 5/5，无跳过。

- 验收证据在 `../视频总结/V4.2-验收/2c-RgunWYNh/`。regression.log 为回归日志。三篇合成笔记经目录改名、整库迁移、删除索引并重建，checks.json 显示六个公开文件及学习记录摘要一致，after.json 中三种状态各 1、收藏 1、待解决 1。conflict.json 为外部手改后拒绝旧指纹。三段私人文本均无搜索命中。失败与复验见 [CHANGELOG](CHANGELOG.md)。
- 学习记录使用本地明文，正常迁移需保留 Learning 和映射。文件锁约束脚本写者，外部编辑器不参与锁。未测真实用户库、大规模性能、跨平台、在线下载、ASR 和真人学习效果。模型、选帧、九读及 B6.3 不变。远端 main 未获授权，本地提交待同步。

**上批记录（2026-12-19 · V4.2 / 2b）** [知识库命令](references/library.md)和[专项回归](tests/test_library.py)覆盖临时库、旧稿、分集、发布、队列、并发及损坏恢复。library / metadata / publish / queue 分别通过 11 / 8 / 9 / 6 项。按 AGENTS 语法检查、全量 84 项（含 90 秒合成片）和 SELFTEST 5/5 通过，无跳过。

- 证据目录 `../视频总结/V4.2-验收/2b-gXwg0xMA/` 含 regression.log 和两份同名不同 P 合成旧稿副本。SQLite 3.46.1 的中文 trigram 探测通过。删除索引并移动整库后重建，before-search.json 与 search.json 一致，checks.json 中两篇正文及两个来源文件的 SHA-256 不变。强制回退与模拟缺 FTS5 通过。
- 仅扫描指定公开目录，查询取最近一次成功索引。临时 ID 随原文变化。目录改名后的已确认映射恢复要求有独立来源证据及唯一匹配。未测真实用户库、大规模性能、实际缺 FTS5 的系统、跨平台、在线下载、ASR 和真人试读。未改选帧、九读或实验原件。远端 main 未获授权，本地提交待同步。

**上批记录（2026-12-19 · V4.2 / 2a）** [单篇接口](docs/cli.md#来源标识与旧稿预览)已接入暂存发布与两种修订。PyYAML 6.0.3 实测。metadata / publish / material / queue 分别通过 8 / 9 / 4 / 6 项，AGENTS 语法检查、全量 73 项（含 90 秒合成片）和 SELFTEST 5/5 通过，无跳过。

- 本地证据在 `../视频总结/V4.2-验收/2a-fW0owqzK/`。regression.log 为最终回归。合成旧稿 preview.json 为 pending，confirmed.json 与 moved.json 一致，before/after.sha256 中原稿摘要一致。首次失败与复验见 [CHANGELOG](CHANGELOG.md)。
- 映射按库内相对路径和原文摘要核对，单篇改名仍需复核。未测在线下载、ASR、跨平台、真实旧库迁移与独立试读。未调整模型、选帧、九读或 B6.3。远端 main 未获授权，本地提交待同步。

**上批记录（2026-12-19 · V4.1 / 1c）** [写作入口](references/summary-template.md)统一深度、类型和交稿核对。[发布回归](tests/test_publish.py)覆盖纯访谈零图重试、九读边界和文字降级。quality / publish / queue 分别通过 7 / 6 / 6 项，按 AGENTS 语法检查、全量 62 项（含 90 秒合成片）与 SELFTEST 5/5 通过，无跳过。

- 本地 `../视频总结/V4.1-验收/1c-l7yyzpud/` 含 before、after、work 与同名检查 JSON。B 锁稿原分仍为 0/5。借助揭盲评审记录修订副本后，按旧题图文能核对 4/5，复现所需的清洗前缀已补，语言匹配启动类型仍缺图证。详见 [CHANGELOG](CHANGELOG.md)。
- 原制作 3 拼图、6 单帧、0 裁切，修订新增读图 0。两份文件均通过，均未逐图核实。未测新片盲评、真实访谈采集、独立试读、在线下载、ASR 和跨平台。模型与选帧不变。远端 main 未获推送授权，保留本地提交。

**上批记录（2026-12-19 · V4.1 / 1b）** [图片路径](scripts/image_paths.py)与[视频时钟](scripts/frame_clock.py)已接入。用 `python3 -m unittest discover -s tests -p 'test_模块名.py' -v` 分项执行 image_paths、frame_clock、timing、result_candidates，分别通过 5、4、3、7 项。按 AGENTS 全量 60 项通过（含 90 秒合成片），无跳过，语法检查及 SELFTEST 5/5 通过。

- 选图重名、移动目录、中文空格括号、编码、代码示例、实际缺图回取和非法路径均有隔离回归。1a 的相对 --work 问题已修复，旧稿只读副本复验结果见 `../视频总结/V4.1-验收/1b-path-nej3k6g8/`。
- 历史三张推荐按原请求回放，时间、SHA-256 均一致，无跨帧跨秒。旧清单偏晚 7 ms 的 seconds 若当作新请求，3/3 跨帧、0/3 跨秒、2/3 哈希改变。复验请使用原 target。日志 `../视频总结/V4.1-验收/1b-huT0rQ.json`，命令见 [CHANGELOG](CHANGELOG.md)。保留历史数据，不全局平移。
- 未测 Windows、macOS、在线下载、ASR 和独立试读。未调整模型、预算或候选参数。远端 main 未获推送授权，本地提交待同步。

**上批记录（2026-12-19 · V4.1 / 1a）** [quality.py](scripts/quality.py) 修复缺记录异常与跨图污染。主计划 §2 的 quality、publish、queue 专项分别通过 7、4、6 项。按 AGENTS 执行语法检查、unittest 全量 50 项（含 90 秒合成片）与 5 项自检均通过，无跳过。修复前失败及复验见 [CHANGELOG](CHANGELOG.md)。

- 本地证据在 `../视频总结/V4.1-验收/1a-kgr68hq7/`。OpenRefine 两份锁稿只读副本各按预期退出 1，列出 14 张缺记录图片。两个 offline 副本文件通过，均未核实、未完成原目标。未改原件与评分。首次相对路径失败日志在同级 `1a-exdtwmgg/`，已在 1b 复验。
- 本批未测在线下载、ASR、跨平台或独立试读。模型、选帧与九读不变。远端 main 未获推送授权，保留本地提交，待推范围用 `git log --oneline @{u}..HEAD` 核对。

交接格式：日期与工作包 ｜ 实际改动与证据路径 ｜ 执行命令和通过、失败、未测 ｜ 阻塞与可继续工作 ｜ 首个未完成任务。完成一批时同步修改页首、进度表和最近记录，避免下次误读。
