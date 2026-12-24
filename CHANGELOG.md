# 变更记录

## 2026-12-24 · 卡片综合与多段回看

- batch-review 新增 --review-existing，校验来源、笔记标识和正文指纹。选取支持同片多段，原主例保持不变，补充证据按时间折叠。跨片说明至少引用两篇本卡来源。
- 副本试验覆盖 27 篇、四张旧卡及一张新卡，核对 526 个本地引用、手改冲突、文末批注、过期预览和重复执行。正式库不变。210 项回归、5 项自检及独立安装校验通过，未实测 Obsidian 界面。

## 2026-12-24 · 001 同步复查

- 正式库与预览内容逐一核对，索引和阅读库复跑无变更。记录新建预览库时的图谱分组检查要求。个人笔记、库配置和备份仅在本地保存。

## 2026-12-24 · 批次预检、结构化交接和知识归并

- 新增只读 batch-review，核对发布清单、分集、来源映射与标题，按领域、确认别名和来源归并多段候选证据。区分待审关系、分歧、缺证据和键冲突。显式选取后生成局部规则建议与卡片草稿。
- 开发版 find-source 可按已确认的其他来源查主笔记。阅读库支持分领域首页、标量矩阵保护。缺口检查分列已确认缺口和未确认术语。
- 离线安装校验、207 项回归及 5 项自检通过。27 篇整批和 26+1 分批副本结果一致，验收 21 处矩阵、两组重复来源、4 卡 14 条出处、手改冲突、批注保留及重复执行。未操作正式库或实测 Obsidian 图谱。

## 2026-12-24 · 知识卡片和阅读库增量更新

- 新增 --cards-gaps，只读列出已确认概念缺少的卡片和出处，旧出处不匹配时提示复核。--cards-patch 按原键追加已审核的卡片、出处、双向关联和学习问题，重复内容跳过。分歧按视频和时间分列，保留原说明。
- 增量模式保留无关手改与可识别的文末批注。正文修改重叠、受管页丢失或旧页将退出管理时暂停整批写入。预览绑定配置、增量和手改，应用前复核，写入失败时尝试回滚。
- 隔离副本从四篇增至五篇，37 张卡增加到 41 张，核对全部出处、关系、内部链接和两处模拟手改。原库只读检查与重复预览均无待写项。独立安装校验、203 项回归、5 项自检通过，专项测试见 tests/test_cards.py。尚未用全新视频或 Obsidian 界面验收。

## 2026-12-24 · 适当丰富快速档与标准档正文

- 将已确认的快速档设为未指定深度时的默认选择，制作示例同步使用 quick。五篇修订更新后，索引和阅读库导出复查无差异。
- 五类模板增加具体的展开提示。快速档只挑少数难点，用原片中的原因、实例或结果帮助判断。标准档检查因果缺口、截图解读与重复信息。没有最低字数，抽帧和读图预算不变。
- 更新开发包摘要。语法检查、196 项回归、5 项自检及独立安装校验通过。按五条既有来源的 P1 转写与画面制作快速档修订，五份文件与 14 幅配图通过核验。未测试真人阅读收益，未替换冻结包。

## 2026-12-22 · 双语首页与 Linux 首次安装

- 增加英文入口、试用图谱、阅读演示、[原创图文示例](examples/illustrated/README.md)及常见问题。命令行检索移入手册。
- 新增 [setup.sh](setup.sh)，独立环境安装核心依赖，自检后按清单安装，拒绝覆盖。临时 Codex 与 DSH 试装、重复安装保护、196 项回归和 5 项自检通过。冻结包未变。

## 2026-12-22 · 家庭网络真实案例

- README 和快速开始改用 [NAT 跨片示例](examples/home-network/开始阅读.md)，附两张 Obsidian 截图与纯 Markdown 示例包。旧练习仍供离线安装和导出测试使用。
- 验证示例互链、ZIP 一致性、原片时间参数及 NAT 双篇命中。194 项回归和 5 项自检通过。

## 2026-12-22 · 开源首页与文档整理

- 首页新增可直接阅读的双篇示例、临时库检索步骤和知识卡片试用数据。拆出[命令行手册](docs/cli.md)，归档设计、实验和发布资料，更新[文档索引](docs/README.md)与交接链接。忽略 Obsidian 本地设置。
- 临时库检索 A17 命中两篇。仓内相对链接与锚点检查、语法检查、194 项回归及 5 项自检通过。未更改运行文件与冻结包。

---

## 2026-12-22 · 4.0.0rc4.dev0 知识卡片阅读视图

- 新增可选 `obsidian --cards`。使用审核后的卡片配置生成根目录使用说明、内容地图、领域概览、学习路线和带时间出处的知识卡。按视频平铺文章，图片移到附件。保留默认导出和预览指纹，拒绝同名冲突和手改覆盖。
- 运行清单增加 cards.py。开发版 70 个文件，原 RC3 交付件未变。补充来源一致性、同词消歧、双向关联、图片迁移、增量更新与失败保护测试。全量 194 项通过，90 秒自检通过。实际三篇笔记复查见 [进度](PROJECT-STATUS.md)，本次未测图形界面。

## 2026-12-20 · RC3 冻结与 Linux 本地试用

- 本地标签 `trial-linux-4.0.0rc3` 固定验收提交 `3f4f9a2` 与交付摘要。新增[试用流程](docs/releases/RC3-TRIAL.md)和[反馈模板](docs/releases/RC3-FEEDBACK.md)。试用数据保留在仓库外，原包未改，浏览器保持关闭。
- 从原包隔离安装并演练待办、示例库检索与收藏，仓库和安装自检、全量 191 项通过。[交接记录](PROJECT-STATUS.md)列出证据位置。尚无实际试用反馈，未正式发布。

## 2026-12-20 · V4.5 / 5b RC3 最终复审

- 新增[旧版原包切换演练](tests/audit_rc3_upgrade.py)，RC1 和 RC2 分别升级与回退通过。补测请求长度歧义及令牌更换，更新[已知限制](docs/releases/RC3-LIMITS.md)。
- [验收证据](docs/releases/V4.5-SECURITY.md)覆盖 10 项安全专项、191 项全量、两处自检和 Linux 隔离回环。最终交付沿用原 ZIP，重建一致。浏览器默认关闭，实机与真人验证暂缓，未发布。

## 2026-12-20 · V4.5 / 5b webhook 安全整改 4.0.0rc3

- 健康响应只报告存活，投递精确校验来源与唯一非空令牌，拒绝异常请求长度，响应不回传存储异常。显式启动时初始化令牌，未配置的浏览器模板不创建按钮。Windows 改前台启动和 Ctrl+C 停止。
- [验收记录](docs/releases/V4.5-SECURITY.md)覆盖 8 项专项、189 项全量、安装包自检与回环收发。默认关闭浏览器接入。实机、实际浏览器联调及真人验证暂缓。保留 RC2，未正式发布。

## 2026-12-20 · V4.5 / 5b RC2 发布候选收尾

- 新增 release.py 的五成员构建和原包审计、5 项回归及[独立限制说明](docs/releases/RC2-LIMITS.md)。保留原始 4.0.0rc2，未正式发布。
- [终验报告](docs/releases/V4.5-CLOSE.md)记录源码重建、离线最小安装、三篇实片复验、隔离队列和回环投递。181 项及自检通过。浏览器接入保持关闭，实机及真人暂缓。

## 2026-12-20 · V4.5 / 5b RC2 跨平台与试读准备

- 增加[原包离线复验](docs/releases/RC2-PLATFORM.md)和拒绝错误摘要的回归。Linux 3 次复验、176 项测试及自检通过，未改发行包。
- [分阶段试读准备](docs/releases/V4.5-READY.md)覆盖线性搜索与 Excel 双版本，已核对练习数据和独立案例。Windows、macOS 实机、Excel 引擎和真人结果待补。

## 2026-12-20 · V4.5 / 5b Linux 环境补验 4.0.0rc2

- 修复 Linux GPU 成功时启动日志误报 CPU，Windows 保留 DLL 预检。补充实际安装说明、宿主探针、转写回归和归档文件名检查。
- [环境补验](docs/releases/V4.5-ENV.md)记录两版 Codex、DSH 发现，RC1 Obsidian 新旧库实测，RC2 两次 GPU 与一次 CPU 回退。175 项通过，干净安装后 SELFTEST PASS。Windows、macOS 实机待验，未发布。

## 2026-12-20 · V4.5 / 5b Linux 发布候选 4.0.0rc1

- [补验报告](docs/releases/V4.5-RC1.md) 记录三类真实素材、独立长片抽查、匿名公网下载、两份官方字幕、分项成本和未测边界。未对外发布。
- 修复有效 SRT 中的空时段导致整份失败、纯音频封面被当作视频及同秒多帧少计。保留时间校验和原选帧参数。新增三项回归，全量 173 项及 SELFTEST PASS，最终外包干净安装和三篇复验通过。

## 2026-12-20 · V4.5 / 5b 独立安装、迁移与发布判断

- 增加 [白名单构建与安装](package.py)、核心依赖和[迁移说明](INSTALL.md)。入口测试从实际 ZIP 安装，新增损坏包、手改保护、30 选 3、搬迁重建和跨篇回归。
- 语法、170 项测试、90 秒合成片及 SELFTEST PASS。真实本地录屏、CPU tiny、本地字幕、回环 HLS 和旧库副本已验。[报告](docs/releases/V4.5-ACCEPTANCE.md) 列出摘要、证据和剩余实片验证，维持开发版。

## 2026-12-19 · V4.5 / 5a 技能入口与跨工作区运行

- [短入口](SKILL.md)按八类请求分流。将未通过 quick_validate 的 whenToUse 并入 description。新增队列、制作和字幕指南，统一解释器与变量、按命令说明失败恢复，移除旧插件探测、读取凭据及过时的抽帧示例。保留图文降级和队列结单约束。补明一级标题与 H1/H2 合计下限。
- [入口回归](tests/test_entrypoint.py) 在含中文空格的临时目录复制技能资源，从另一工作区实际执行文档命令。覆盖隔离入队与认领、无下载器的本地 SRT、发布复验、低清退出 3、解释器失败、知识库读写与导航预览。按 AGENTS 语法检查、全量 165 项及 SELFTEST PASS，专项 `python3 -m unittest discover -s tests -p test_entrypoint.py -v` 通过 8 项。
- 证据目录 `../视频总结/V4.5-验收/5a-rSmZXaBC/`。red.log 是原入口 6 项未通过。first.log 中测试定位 init 命令时漏掉 --library，修正后通过。独立试用短稿首次标题不足，补充来源与限制后发布。forward-red.log 复现零图多余提示及术语表旧命令。更新示例并修正 check-notes.py 的零图显示，仅无图片、无图注且计划上限为零时免缺帧提示。降级稿仍不能结单。
- regression.log 保存最终专项、全量与下载器预检。verify.py 在已有独立试用材料上另建最终副本复查，checks.json 记录本地引用、队列与成品。未把源码隔离验证计作 5b 安装包、在线下载、ASR 或宿主自动触发验收。

## 2026-12-19 · V4.4 / 4b 跨片比较与收藏路线

- [跨片指南](references/synthesis.md)和 SKILL 入口增加 compare 与 route。逐条核对宿主提供的共同点、差异、前提、冲突和新增信息引用，提示同源与缺口。按前置 ID、同领域确认概念、收藏和进度安排顺序，待核对分支不阻塞独立课程。路线保存需显式 --save，拒绝覆盖和越界。私人批注与问题不进入结果。
- 本地 `../视频总结/V4.4-验收/4b-LHQCb1iP/` 的 red.log 记录命令缺失时 11 项失败，first.log 为首次通过。独立验收首次 init 后漏建索引，route 按预期退出 2，见 missing-index.json。补 index 后复验，通过后又将前置 ID 提示改为课程名称和 ID，最终证据在 verified/。
- 按 AGENTS 执行语法检查、全量 157 项与 SELFTEST PASS，专项 `python3 -m unittest discover -s tests -p test_synthesis.py -v` 通过 19 项。复验将 verified/check.py 复制到空白证据目录，在仓库根运行副本。三份合成笔记经检索、引用、路线预览与显式保存，10 个已有文件 SHA-256 不变。迁移后 rebuild --no-fts 结果一致，markdown-it-py 核对三条路线链接。宿主整理的 verified/三篇对比.md 另附原文定位。未验证真人收益和真实片源。

## 2026-12-19 · V4.4 / 4a 单篇分段追问

- [单篇指南](references/followup.md)与 SKILL 入口接入 search --per-note 和 followup。复用 show、学习记录的原稿校验和 evidence.lookup。按章节分页，按显式时间窗核对来源、分集和相交转写。新存档保留来源文件中的 part 和 source_id。区分字幕、原始识别及处理文本。遇到未命中、重名、未知来源、存档缺失或损坏、原片失效和分集冲突时说明可用边界。
- 证据目录 `../视频总结/V4.4-验收/4a-mBihgCGH/`。red.log 初测命令缺失且测试将整数直接传给子进程，改用字符串。first.log 的检查把提示中的「原话」误判为转写泄露，改查具体测试值和 segments。初轮 137 项通过后，检索.json 暴露前三条全来自同一篇，distinct-red.log 记录缺少按篇选择。新增按篇选项后 final/检索.json 对应三篇的正文命中，保留原逐章检索。
- 从仓库根运行 `python3 -m unittest discover -s tests -p test_followup.py -v` 通过 18 项。按 AGENTS 语法检查、全量 138 项与 SELFTEST PASS，见 final/regression.log。独立复验可把 final/check.py 复制到新的空证据目录，从仓库根运行其路径。合成字幕窗口 [13,17) 只取两条，两个边界外片段均排除。三篇原稿、来源、索引、学习记录与私有材料等共 13 个文件 SHA-256 不变。未实测真实视频、真人效果或语义冲突自动判断。

## 2026-12-19 · V4.3 / 3b 可选 Obsidian 导出

- 新增 [obsidian 子命令](references/obsidian.md)，复用 3a 的已确认关系与相对链接。显式选择独立 Vault 及子目录，先预览再按摘要确认。复制公开稿、引用 JPG 和导航。保护陌生文件、手改稿、Learning 及全局设置。退出只移除清单。新增[原创示例](examples/obsidian/Vault)和关系配置。
- 初始 6 项因命令未实现失败，见 `../视频总结/V4.3-验收/3b-bcElizmr/red.log`。实现后扩至 9 项，全量 119 项通过。再加专用清单版本及同名 JSON 拒绝测试。按 AGENTS 运行语法检查及全量 120 项，含 90 秒合成片，无跳过，SELFTEST PASS。专项用 `python3 -m unittest discover -s tests -p test_obsidian.py -v`，10 项通过。
- 该目录 final/regression.log 为最终结果。final/check.py 在空白证据目录运行，markdown-it-py 3.0.0 解析示例 3 页 5 条引用，退出后新旧库各 8 页 37 条引用均可达，Pillow 校验图片。两篇均双向链接唯一键，重复应用无写入差异，摘要见 final/checks.json。未连接桌面，未测 GUI、真实用户库和其他平台。

## 2026-12-19 · V4.3 / 3a 通用关系与离线导航

- 新增 [领域与别名规则](scripts/relations.py)和[独立 Markdown 导航](scripts/navigation.py)。以 .video-notes/relations.json 记录确认的规范名、别名和按稳定 ID 指定的分类。保留原稿及原称，笔记别名和术语纠错表不用于概念合并。search、related、stats 使用索引中的分类。没有规则时 related 只列同领域同名候选。见[操作指南](references/library.md#通用-markdown-导航)。
- navigate 默认只读预览，--apply 按路径和内容摘要仅更新受影响页面，移除未手改的失效生成页。发生覆盖冲突时预检中止。独立单篇导航连接原稿与概念，移开导航后发布复验仍通过。整批不保证原子性，中断后可重跑。
- 首次 test_graph 因 navigate 未注册失败。首轮实现中集合与字典求并集失败，改用路径键集合。test_upgrade 复现旧索引预览被版本检查拒绝，改为兼容版本 1 只读预览和 index 临时库升级。用 `python3 -m unittest discover -s tests -p 'test_模块名.py' -v` 复验 navigation、library、learning、metadata、publish、queue，分别通过 14、11、12、8、9、6 项。AGENTS 语法检查、全量 110 项含 90 秒合成片及 SELFTEST 5/5 通过，无跳过。
- 本地证据 `../视频总结/V4.3-验收/3a-Ac5Xjr1a/` 保存 regression.log、迁移后库和各命令 JSON。用两篇表格稿的“联接”“连接”确认“数据连接”，网络稿同名词单独保留。整库迁移及重建后重复应用无变化。markdown-it-py 3.0.0 仅用于验收，按 CommonMark 读取 10 页 55 个链接，解码后目标均存在且位于库内。三份原稿与学习记录哈希不变。未测真实用户库、大规模、跨平台、Obsidian GUI、在线下载、ASR 和真人学习效果。下一项 3b，远端 main 未获授权，待推范围见 `git log --oneline @{u}..HEAD`。

## 2026-12-19 · V4.2 / 2c 独立学习记录与统计

- [learning.py](scripts/learning.py) 接入 [progress 与 stats](references/library.md#学习记录与统计)。按稳定 note_id 写 Learning 下的独立 Markdown，兼容旧 YAML。状态可回退，收藏、阅读时间、批注及问题均显式更新。默认查询不显示私人文本。按状态、领域、收藏数、待解决问题数和最近阅读汇总。原稿、发布摘要、任务队列与 SQLite 不写入学习数据。
- 首次 test_read_only_and_legacy 因 progress 未注册失败。新增 test_stale_source 复现手改原稿后仍能写学习记录，修复为复核当前文章与索引指纹，并检查记录来源。验证两个进程持相同指纹时一个成功、一个冲突，手写区与未知字段保留，模拟替换失败后旧记录不变，队列与学习状态双向隔离。
- 使用 `python3 -m unittest discover -s tests -p 'test_模块名.py' -v` 复验 learning、library、metadata、publish、queue，各通过 12、11、8、9、6 项。AGENTS 语法检查、全量 96 项含 90 秒合成片与 SELFTEST 5/5 通过，无跳过。
- 证据 `../视频总结/V4.2-验收/2c-RgunWYNh/` 含 regression.log、迁移后库、before/after、conflict、checks 及 privacy0～2 JSON。三篇合成笔记、两个领域，迁移重建后六个公开文件和学习记录摘要一致。私人批注、手写区、问题原文均未命中检索，未出现在重建的 SQLite 字节中。未测真实用户库、大规模、跨平台、在线下载、ASR 或真人学习效果。下一项 V4.3 / 3a。远端 main 未获写入授权，待推范围用 `git log --oneline @{u}..HEAD` 核对。

## 2026-12-19 · V4.2 / 2b 本地索引与发布联调

- 新增 [库命令](scripts/library.py)、[SQLite 索引](scripts/library_index.py)及[操作指南](references/library.md)。支持 init、scan --dry-run、index、rebuild、find-source、search、show、related。显式选择库和笔记子目录。按指纹更新变更项，临时副本校验后原子替换。中文三字片段探测与规范化子串回退均有覆盖。
- 旧稿仅有来源时使用临时标识，保留明确确认的独立映射。原路径消失且来源、摘要唯一匹配时可在改名后恢复标识。队列 claim --library 查同源，另建修订需指定前版。组装传 --library 时复验后入库。模拟损坏验证成品保留、待重建标记、独立重建及队列核验。原有单篇路径继续可用。
- 首次 test_roundtrip 因 library.py 缺失失败，test_publish_and_queue 首次因 claim 不识别 --library 失败。实现后按 `python3 -m unittest discover -s tests -p 'test_模块名.py' -v` 复验 library、metadata、publish、queue，各通过 11、8、9、6 项。按 AGENTS 执行语法检查、84 项全量回归（含 90 秒合成片）、SELFTEST 5/5，无跳过。
- 本地 `../视频总结/V4.2-验收/2b-gXwg0xMA/` 含 regression.log、样本、移动后库和各命令 JSON。按指南建库并放入两份合成旧稿，中文检索“合并数据”命中两节，p2 链接仅命中第二篇。删除临时索引、移动库、重建后结果一致，四个文件摘要不变。未测真实旧库、大规模性能、实际无 FTS5 的系统、在线下载、ASR、跨平台及真人试读。下一项 2c 独立学习记录。远端 main 未获授权，待推范围用 `git log --oneline @{u}..HEAD` 核对。

## 2026-12-19 · V4.2 / 2a 单篇元数据与旧稿兼容

- 新增 [metadata.py](scripts/metadata.py) 和 PyYAML>=6。按 BV 分集、YouTube ID 或本地内容 SHA-256 标识来源，清除链接跟踪参数。未知来源待确认。暂存时分配 note_id，先写文件头再生成发布清单。正文检查、代码检查与补图跳过文件头，阅读时长默认未知。零图及有图修订保留前版和独立 ID。无标识的单篇旧稿用旧文件摘要定位前版。
- [单篇操作](docs/cli.md#来源标识与旧稿预览)默认只读。显式确认才写库内独立映射。未知版本报告 unsupported，标识冲突、映射过期、非法 YAML 拒绝写回。未知字段保留值，重排 YAML 不保留注释。私有证据流程未改。
- 先运行 test_metadata.py 因缺 metadata 模块失败。接入后 test_material 的本地修订旧断言把完整文件与裸正文比较失败，改为分别核对正文、来源摘要、原件字节、修订 ID 与关联。用 `python3 -m unittest discover -s tests -p 'test_模块名.py' -v` 复验 metadata、publish、material、queue，分别 8、9、4、6 项通过。按 AGENTS 语法检查、全量 73 项含 90 秒合成片及 SELFTEST 5/5 通过，无跳过。
- 证据目录 `../视频总结/V4.2-验收/2a-fW0owqzK/` 保存 regression.log 和合成旧稿预览、确认、整库移动回读结果。移动前后 JSON 逐字节一致，旧稿 SHA-256 不变。单篇改名的映射恢复留给 2b 核对。未测真实旧库、在线下载、ASR、跨平台和真人试读。下一项 2b 库级扫描、索引、检索与重建。未获远端 main 写入授权，待推范围见 `git log --oneline @{u}..HEAD`。

## 2026-12-19 · V4.1 / 1c 轻量字段核对与单篇验收

- [写作入口](references/summary-template.md)按 plan.py 区分三种深度与五种类型。SKILL、任务卡和类型模板统一配图范围、零图与文字降级、总预算和失败处理。字段核对由写作者在原文或图注完成，脚本不推断语义。默认模型、抽帧和预算不变。
- 选择已有语言类型反例的 B 稿。从 `../视频总结/B6.3-结果帧/OpenRefine-books/01/evaluation/run-02-offline` 复制两份，正文与 run-02 锁稿逐字一致后只改 after。使用 blind/main.md、verdict.md 和 evaluation/trace.md 的既有观察，包含原作者仅用拼图定位的内容。原锁稿、评分和逐图状态不变。下表是开发者后验复核，不能据此估计普通制作的提升。

| 原五题 | 核对前缺口 → 工作副本 | 产品口径（对象、关键值、可见结果、时间） |
| --- | --- | --- |
| 导入 | 补项目 som280ff 与建成后 9 rows，22:48 | 前后均有书目表和导入方法，修订明确建成后的表内行数。临时名通常可省 |
| 清洗 | 补 Availability 前缀 `Availability:Physical version at ASC: ASC;` 换为空字符串，10:16、12:16 合证本步九格 | 前缺精确值，后可核对。后缀原文未补，不声称复现全部清洗 |
| 出版年 | 补 17:17 建列填充九行 | 前后均有源列、四位规则、目标列和空值。填充行数不代表有效年份数 |
| URL | 补 18:17 的 grel:value 与初建九行 | 原稿已有复制、后续拼接与链接结果。修订分清初建与拼接次数 |
| 语言 | 20:22 仍选 republic，22:48 已匹配，明确无法倒推启动类型 | 前后均缺执行时选中 Q34770 的证据。讲述与结果分别保留 |

- 原五题文字齐全 1→5，已有图证 4→4，图文同时完整 0→4，分母均为 5。ISBN 零变更反例无虚报。产品另按每题能否确认必要输入、动作及对应结果计，排除临时名和示例数量，导入需明确建成后的表，URL 以生成链接为结果。前 2/5（年份、URL），后 4/5。只评上述五项。
- 在仓库根设置 `R=../视频总结/V4.1-验收/1c-l7yyzpud`，对 before、after 分别运行 `python3 scripts/check-notes.py "$R/after/index.md" --work "$R/work" --json`（替换子目录）。检查器统计中文 2020→2267，含标记与链接的全文字符 5154→5735。各 14 图，沿用原日志 3/6/0，新增读图 0，历史评审额外成本未计。两份文件 PASS，verified 与 original_complete 均为 false。原 100% 的就近出处告警已修，两处额外候选 20:22、31:25 不在普通 64 帧索引，保留告警与原时间，见 1b 复抽记录。
- 合成访谈按主持人提问与嘉宾个人经验核对，未引申学习效果。零图空日志，误引缺图阻止发布，修正后原文发布一致，重试 REUSED。另测图文转文字不能完成原单。预算测试首跑缺两图元数据，补齐测试夹具后九读通过，第十读即使各分类未超也阻止发布。
- 主计划 §2 专项 quality、publish、queue 通过 7、6、6 项。按 AGENTS 语法、全量 62 项和 SELFTEST 5/5 通过，无跳过。未测范围与下一项见 [交接](PROJECT-STATUS.md)。


## 2026-12-19 · V4.1 / 1b 图片路径与视频流时间边界

- 修改前路径 4 项含子用例 13 处失败，时钟 3 项含子用例 16 处失败。旧解析截断括号并误读代码示例，含 .. 的工作路径误报记录损坏。负容器起点时 0.997 秒被标为 1.004 秒，视频延迟开始时首帧误报 2.009 秒，部分请求取错帧。
- 选图规范化文件名并避开现有文件和记录。校验、发布、补图共用正文图片规则，按实际路径去重。CLI 逐段核对工作路径，图片仍限定在直属 images 目录。回归覆盖移动后读取、编码缺图回取、重复执行、路径越界和符号链接。
- frame_clock.py 以视频流起点与时间基定位，按原始 PTS 取不早于请求的首帧。补图、稳定帧及离线候选共用实现。间隔抽帧与候选规则未改。合成片从头解码比对帧内容及时间，覆盖负起点、视频延迟、非整数帧率、整秒前后、同帧去重、片尾及九位小数回取。
- OpenRefine 旧清单三处 1222.087、1645.167、1885.767 秒按原请求复抽为 1222.080、1645.160、1885.760 秒，与独立 ffprobe 和历史图摘要一致。若直接用旧偏晚值作请求，分别得到 1222.120、1645.200、1885.800 秒，均跨帧未跨秒，前两张摘要变化。旧记录保留。两份成稿校验副本均未使用这三个偏晚值，run-02 副本里两处对应记录为 1222.08 和 1885.76 秒。
- 语法、路径 5 项、取帧 4 项、源时钟 3 项、候选 7 项均通过。全量 60 项通过，无跳过，SELFTEST PASS 5/5。未测平台和本地日志见 PROJECT-STATUS。可选只读复验命令如下。

```bash
sample=../视频总结/B6.3-结果帧/OpenRefine-books/01
python3 tests/audit_candidate_clock.py "$sample/shared/source.webm" "$sample/run-02/results/manifest.jsonl"
```

---

## 2026-12-19 · V4.1 / 1a 逐图记录校验与失败恢复

- 修复前新增 quality 用例首次运行 6 项，含子用例共 17 处失败。缺首图记录触发 UnboundLocalError，缺第二张沿用前图裁切，非有限时间触发 OverflowError。
- scripts/quality.py 独立校验各图尺寸、裁切、摘要、时间与复核字段。必需记录缺失或损坏时退出 1，JSON 保留相对路径、原因和补救提示。无效记录不推断来源和放大状态。保留旧稿只读检查与纯文字交付。含图稿件各类型均需达标且已核实才能关闭原目标。
- tests/test_quality.py、test_publish.py、test_queue.py 分别通过 7、4、6 项，覆盖缺首图、缺次图、全缺、损坏记录、预览、待复核、发布拦截及补齐后重试。Shell 与 Python 语法检查通过，全量 50 项通过，含 90 秒合成片，SELFTEST PASS 5/5。
- OpenRefine 原稿副本各检出 14 处缺失，修复副本文件通过、视觉待核。日志位置和含 .. 工作路径问题见 PROJECT-STATUS。未重跑盲测或在线链路。

---

## 2026-12-19 · B6.3 首片盲评完成

- 两组各九读、14 张图，封存和锁稿摘要校验通过。匿名主评完整均 0/5，原图可核实均 4/5。未达复验门槛，暂不启动第二片。
- 保留初检失败及副本复验结果，登记缺元数据异常和推荐时间偏差。详见实施记录 §11。未修改默认流程或脚本。

## 2026-12-19 · B6.3 首片封存

- 登记 OpenRefine 首片与备用片，封存评分、随机映射和共用材料。更新首片清单及交接入口，详见实施记录 §10。原件、答案、转写和图片均留在仓库外。
- 冻结摘要、7 项专项、41 项回归、5 项自检、167 条归档和 155 个共用文件校验通过。CPU 转写完成，CUDA 未测。两组尚未制作，未判增益。

## 2026-12-19 · B6.3 离线候选原型

- 新增独立结果帧 CLI 和合成回归。保留操作原图，按实际时间去重、比较局部变化和后续稳定性，检测明显跳转。普通计划与发布检查保持不变。
- 专项 7 项、全量 41 项、90 秒源时间核对和 5 项自检通过。两组合成提交得到候选，另五组弃选。旧图仅作字段复查，新片增益未测。见 [实施记录](docs/research/B6.3-RESULT-FRAMES.md#9-离线实施记录)。

## B5.3 至 B6.2 · 高清录屏工程验证

- [验证记录](docs/research/B5-VALIDATION.md)更新两次回放、Excel 和 Inkscape 独立制作、Linux SVG 复现及编辑后画面局部对照。保留默认选帧方式与读图预算，用户试读未测。

## B5 第二批 · 高清第三版与试读准备

- [执行记录](docs/research/B5-EXCEL-BENCHMARK.md)补齐工作簿对象、明细和加载结果，完成 20 张原图发布与 32 次读图成本记录。两版离线副本与原件摘要通过核对。
- 仓库外准备独立发放的阅读包、闭卷题、合成练习及评分材料。34 项回归和 5 项自检通过。Excel 预演和两组独立试读待执行。

## B5 第一批 · Excel 标杆读图校验

- plan.py 的 --b5-excel 仅用于指定教程第 1 P 的原目标制作。保留全部读图次数、分项及合计超额，仅将预算超额降为警告。复查时用 --budget-log 指向评测目录的原始日志。
- 同一份 16 次记录验证普通任务发布失败、标杆报告总超额 7 次并发布。缺失或空日志、错误分集、缺图拒绝发布。34 项回归和五项自检通过。

## B5 · Excel 标杆制作与对照试读计划

- [计划](docs/research/B5-EXCEL-BENCHMARK.md)放宽标杆读图次数并逐次记录成本，列出发布校验前置项。新增 [B5 试读表](references/b5-reading-trial.md)，分开记录闭卷理解、独立操作、求助与新旧版差异。
- 已检查相对链接、表格列数和分阶段发放顺序。专用校验尚待实现，本次未改变普通任务预算，未开展试读。

## B4.4.1 · Excel 实片解码和四点复查

- [实测记录](docs/research/B4-HD-RESULTS.md)补充两次匿名获取 1080P 的源尺寸、时间与画面对照。验证 39 张截图尺寸及时间，比较两次 46:04 字节一致性。15:00 和 46:08 补足关系与公式证据，独立操作仍未测。
## B4.4.1 · 锁定下载器并在联网前核验版本

- requirements.txt 引入单独的下载依赖文件。统一下载器入口，优先使用显式路径或项目虚拟环境。匿名探测、补图、取帧及复测共用版本检查和隔离选项，来源记录保留实际版本。本地输入免检。
- 验证旧版、缺失、正确版本及本地输入。33 项离线回归（含 90 秒时钟样本）、五项自检通过；系统 2026.03.17 保持不变。

## B4.4.1 Windows 历史日志与版本对照

- [核对原运行日志并隔离复测](docs/research/B4-HD-RESULTS.md)。三条视频在 yt-dlp 2026.10.26 下均列出 1080P，2026.03.17 仅选到 480P。未下载媒体或变更系统依赖。

## B4.4.1 旧版高清来源复查

- [同片对照](docs/research/B4-HD-RESULTS.md)确认历史源尺寸，记录三条视频的匿名选档结果。修正自动发现 Cookie 的旧说明，补充本地原片使用步骤。90 秒本地合成高清样本得到 6 帧、6 条时间记录。

## B4.4.1 第二批 · 高清来源与实际解码

- 新增 hd_retest.py，指定匿名第 1 P 或只读本地来源，显式查询字幕目录，在 46:04 验证解码并记录待复核项。修复实验路径含上级目录时的参数错误。
- [本轮复查](docs/research/B4-HD-RESULTS.md)未取得 1080P，按计划停止。合成高清样本验证取帧、档位选择、时间轴异常与取消，31 项回归和五项自检通过。

## B4.4.1 第一批 · 投递与来源隐私

- CLI、投递服务与素材探测共用公开链接处理，保留分 P，移除访问参数、身份信息和片段。投递日志只记录任务 ID。旧队列不主动改写。
- 用模拟访问参数核对入队结果、终端与日志，验证歧义分集被拒绝。执行离线回归、90 秒样本与五项自检。

## B4.3 · 同教程四点复查

- 新增 frame_trial.py 保留原生帧和固定阅读宽度对照，补图记录解码时间。见[实验记录](docs/research/B4-RESULTS.md)。两档均只完整辨读金额，高清和独立操作未测。
- 验证两档实片四点、两张补充帧和离线样本尺寸与时钟，运行回归和五项自检。

## B4.1 第二批 · 统一选源和修订

- 匿名探测与只读本地输入共用获取和补图流程。按目标选档，实测源尺寸，弹幕排除，低清保留待选择。支持仅字幕文字路径及新目录修订。
- 离线验证多档候选与实取不符、分集和起点冲突、原片哈希、手改正文、修订发布与移动后对照。执行全套回归和自检。

## B4.1 第一批 · 文件与画质分开验收

- plan 记录目标与本次选择，选图写入 images.json，发布校验逐图尺寸、时间、摘要和图注，队列复核原目标。文字降级可零图保存。
- 复现并修复 480P 冒标 1080P，覆盖原生高清未核实、旧片源未知及文字降级拒绝结单。运行离线回归、90 秒时钟样本和五项自检。

## 未发布 — 产品与架构设计

- 新增 [第一阶段修改方案](docs/research/PHASE-A.md)，记录文件误删、校验误报、档位冲突和队列更新的复现结果及分批验收条件。在临时目录运行默认与指定 python3 的自检、图片和代码检查、组装及队列读写样例，核对文档链接。本次仅修改文档，修复待实施。
- 新增 [产品需求](docs/design/PRD.md) 和 [技术架构](docs/design/ARCHITECTURE.md)，从 README 提供入口。记录成本优先级、分层阅读、本地检索与可选 Obsidian 集成。未改变运行逻辑。
- 验收方式：检查文档链接与需求编号，对照当前脚本确认已实现功能和规划分开描述。

## v3.3.1 — 队列可删（2026-12-10）

新增 `scripts/queue.py rm`：

```bash
python scripts/queue.py rm 15                        # 按行号或 id
python scripts/queue.py rm --match 数维杯 --dry-run    # 按标题/URL 子串，先列不删
python scripts/queue.py rm --match 数维杯              # 真删
```

删除前自动备份成 `queue.jsonl.bak-<时间戳>`，删错了直接拷回来。

首用：清掉队列里 11 条「数维杯」（10 条已完成历史 + 1 条从 11-20 一直 pending 的完整跟练），保留今天投的 6 条美赛与早先 4 条（Git / Anthropic / 拉普拉斯两讲）。21 条 → 10 条，pending 7 → 6，`/health` 同步。

---

## v3.3 — 队列跨工作区（2026-12-10）

起因：用户要换工作区。原先把队列和服务放在 `<工作区>\.webhook\`，换个目录就找不到队列，数据还跟代码混在一起。

### 数据外置（与工作区无关）

```
%USERPROFILE%\.dsh\video-notes-hook\
├── queue.jsonl     # 投递队列
├── hook.log        # 启动/入队日志
└── token.txt       # 校验串（迁移时原样保留，已装的篡改猴脚本不用重装）
```

数据目录可用 `VIDEO_NOTES_QUEUE_DIR` 覆盖（自测、开第二条队列）。仓里不放任何队列数据。

### 代码入仓 `webhook/`

- `hook_server.py`：数据目录改为全局路径（启动时 `makedirs`）；入队记录加 `id`（8 位）；`GET /health` 现在返回 `queue` / `data_dir` / `pending` / `done`。
- `bili-notes.user.js`：改成模板，`__TOKEN__` 由安装时替换，避免把校验串提交进 git。
- `start-hook.bat`：从 `%~dp0` 起服务，打印队列位置。

### 新增 `scripts/queue.py`

```bash
python scripts/queue.py path                      # 任何 cwd 都打印同一份路径
python scripts/queue.py list [--all|--json]
python scripts/queue.py add URL --title 标题
python scripts/queue.py done 15 --out 视频总结/xxx   # 行号或 id
python scripts/queue.py fail 15 --note "缺 yt-dlp"
python scripts/queue.py migrate                   # 给老记录补 id
```

- 写队列用临时文件 + `os.replace`，不原地改。
- 被管道捕获时强制 UTF-8 输出（Windows 默认 GBK 会让中文变乱码，这次实测踩到）。

### 文档

`SKILL.md` 新增「队列模式（跨工作区）」一节（触发词、命令、产物落在当前工作区），资源表补 4 行；`README.md` 补「投递队列」章节与目录表；`AGENTS.md` 加一条「队列数据不进仓」。

### 验收

| 项 | 结果 |
| --- | --- |
| `C:\Windows\Temp` 下 `queue.py list` | 打印 `…\.dsh\video-notes-hook\queue.jsonl`，7 条 pending |
| `curl /health` | `{"ok":true,"pending":7,"done":14}` |
| 错误 token POST | 403 |
| 旧队列迁移 | 21 行原样搬过去，补 id 21 条 |
| `selftest.sh` | PASS 5/5（第 5 条验「换 cwd 仍读到同一队列」） |
| 旧 `.webhook\` | 只留转发 `start-hook.bat` + `读我.txt` |

---

## v3.2.1 — fix: 图片时间戳取整（2026-11-20）

`pick-images.py` 之前用四舍五入算时间戳：索引 `387.6s` → `06:28`，而 `frames_index.txt` 与图注都是截断的 `06:27`，造成自检 WARN、补图时也对不上。改为 `int(exact)` 截断，三处一致。

---

## v3.2 — 批次三：可维护性（2026-11-19）

对应方案 O6 / O7 / O9 / O10 / O11。

### O11 `scripts/selftest.sh`（新增）

30 秒自证，四条断言：

1. 合格样本 → `check-notes` PASS
2. 缺一张图 → FAIL 且退出码 1
3. 图注时间不在 `frames_index.txt` → WARN
4. 语法错的代码块 → `verify-code` FAIL

现场造图（ffmpeg testsrc 1920×1080）与索引，跑完自动清理。踩坑记录：Windows 上 python 往文件里写中文默认 GBK，grep 匹配不上，所以脚本开头 `export PYTHONIOENCODING=utf-8`。

### O7 读图预算机制化

`check-notes.py --budget-log`（批次一已实现）在本批补齐用法：每读完一次图往 `WORK/readlog.txt` 追加 `sheet 1` / `frame 12` / `crop 1`，收尾由自检器统计「拼图 / 单帧 / 裁切」三项并给超预算 WARN。SKILL.md 第 6 步写清这套动作。

### O6 `references/task-template.md`（新增）

长视频派子代理的任务卡：视频信息、类型与骨架、转写与帧索引路径、图注与命名硬规则、读图预算、完事必跑的命令、禁止清单。派发话术只有一句「先读 `WORK/task.md`，按它执行」。

**不做硬隔离**：没有子代理能力时原地照 SKILL.md 做，行为一致；类型判断这种需要全局上下文的步骤不外包。

### O9 `stable` 参数经验值

SKILL.md 的 math-code 段补了一张「症状 → 调法」表（候选过少 / 过多 / 只覆盖前段），数值全部来自本机实测：3B1B 27:49 动画课用 `SCENE_T=0.012 SETTLE=2 MAXF=140` → 候选 650、保留 130 帧、覆盖 0:00–26:55。

### O10 路由隔离

不删触发词（会伤到自己的匹配），改为在 SKILL.md 开头加一句显式边界：只做总结/要点/时间轴/视频转文字，不产出逐段全覆盖长笔记，共存时用 `video-note`。

### 涉及文件

新增：`scripts/selftest.sh`、`references/task-template.md`
修改：`SKILL.md`、`README.md`、`CHANGELOG.md`、`AGENTS.md`

### 验收

```bash
bash scripts/selftest.sh      # SELFTEST PASS（4/4）
```

---

## v3.1 — 批次二：准确率与边界（2026-11-19）

对应方案 O4 / O5 / O8。目标是**把干预提前到 ASR 之前**，并且**不再静默降质**。

### O4 `transcribe.py --initial-prompt`

- 新增 `--initial-prompt`，透传给 faster-whisper 的 `initial_prompt`
- 空串会被 faster-whisper 当成有效提示，故判空后才传；>60 字给 WARN（超长会带偏断句）
- 约定：一行、只放专名、≤60 字

### O8 术语表分领域包

- `references/glossary.md` 重组为 `## 通用（所有领域都套，含产品名）` / `## 数学建模` / `## Git 与命令行` / `## 视频与剪辑`
- 新增共用模块 `scripts/glossary.py`（`load_glossary(path, domain)` + `apply_glossary`），`transcribe.py` 与 `merge-transcript.py` 都改成 import 它，消除两处重复实现
- 规则：`--domain 数学` 取「通用」节 + 标题含「数学」的节；省略则全量套用（向后兼容）
- 实测：全量 61 条 / 数学域 27 / Git 域 42 / 视频域 16（含通用）；`--domain 数学` 不再误替换 `Gate => Git`

### O5 退出码语义化

- `fetch-hd.sh`：启动检查 `yt-dlp/ffmpeg/ffprobe/python` → 缺则 `exit 2`；源宽 <1280 → **删掉半成品并 `exit 3`**（除非 `ALLOW_LOWRES=1`）；读不到视频流或时长 <3s → `exit 4`
- `transcribe.py`：音频不存在 → `exit 2`；所有模型/设备组合失败 → `exit 4`
- `merge-transcript.py`：解析不出句子 → `exit 4`
- `SKILL.md` 失败分支表加「退出码」列，并写明**只有 3 允许停下来问用户**，其余自行降级并记 WARN

### 涉及文件

新增：`scripts/glossary.py`
修改：`scripts/transcribe.py`、`scripts/merge-transcript.py`、`scripts/fetch-hd.sh`、`references/glossary.md`、`SKILL.md`、`README.md`、`CHANGELOG.md`

### 验收

- `transcribe.py /nope.m4a` → 退出码 2；`merge-transcript.py 空文件` → 退出码 4
- 术语分节：`Gate Hub` 在 Git 域正确变成 `GitHub`（曾经因为分节把它挪走而退化成 `Git Hub`，已修）
- `--help` 里 `--initial-prompt` / `--domain` 均在

---

## v3.0 — 批次一：产物闭环（2026-11-19）

对应方案 O1 / O2 / O3。目标是**让产物自己证明自己**，且缺图能补。

### O1 成品自检器 `scripts/check-notes.py`（新增）

把「人工勾选 7 条」变成可执行断言。

- 校验：图片存在 + JPEG 宽度 ≥1280 + 数量 10~15 + 命名是否带时间戳 + 图注格式 `*mm:ss 内容（1080P）*` + 图注时间是否真落在 `frames_index.txt` 里 + 数字附近有无 `（画面/讲述 mm:ss）` + 素材目录残留音视频 + 有无 `source.json`
- 选项：`--work` `--min-img/--max-img` `--min-width` `--budget-log`（读图预算统计）`--json`
- 退出码：0 全过 / 1 有 FAIL / 2 用法错误
- 特意不做文风评价，只查规范里写死的东西

**验收**：三条已有笔记全部 PASS（旧笔记给「旧命名」「无 source.json」WARN）；删一张图 → FAIL 且退出码 1。

### O3 真实时间戳 + `source.json`（`fetch-hd.sh` 改造）

- `interval` 分支也走 `showinfo`，`frame_times.txt` 记录每帧真实 `pts_time`，不再用 `(i-1)*EVERY` 反推
- `frames_index.txt` 增第三列：精确秒数（如 `162.0`），图注需要更细的时间点时直接抄
- 帧数与时间戳行数不一致时告警（索引错位的早期信号）
- 落盘 `source.json`：url / title / bvid / 原始宽高 / 时长 / 抽帧宽度 / 模式 / 抓取时间
- `KEEP_FRAMES=1` 时旧帧归档到 `frames.bak/frames-HHMMSS/`，不再无条件 `rm`
- Windows 下 yt-dlp 输出中文标题需 `PYTHONIOENCODING=utf-8`，否则写入 `source.json` 的是 GBK 乱码

**验收**：`MAXF=12` 跑一次，`wc -l frame_times.txt` = 12 = 帧数，索引时间单调递增且与 `frame_times` 一致。

### O2 图片带时间戳 + `refetch.sh`（新增 `pick-images.py`、`refetch.sh`）

- 新命名：`images/01-00-06-48-融资结构图.jpg`（序号-时-分-秒-slug）
- `pick-images.py`：按帧号选图并自动命名，`--list` 列全部帧与时间
- `refetch.sh`：读 `source.json` → 只下 ≤720P → 按文件名反解时刻 → 补回缺失/低清的图；支持 `--dry-run`、优先复用本地 `refetch.mp4`
- 旧命名图片：`check-notes.py` 只给 WARN，不判死（向后兼容）

**验收**：删图 → `refetch.sh` 补回 1920px 且文件名正确（含中文 slug 不乱码）；`check-notes.py` 回到 PASS。

### 涉及文件

新增：`scripts/check-notes.py`、`scripts/pick-images.py`、`scripts/refetch.sh`、`CHANGELOG.md`
修改：`scripts/fetch-hd.sh`、`references/summary-template.md`、`SKILL.md`、`README.md`、`AGENTS.md`

---

## v2.1 — 五类正文模板 + 数学/代码档（2026-11-19）

- 五份正文骨架：tutorial / explainer / opinion / interview / mathcode（`summary-template.md` 改为类型总入口）
- `MODE=stable` 稳定帧抽帧（`extract-stable.py`）：scene 找版面变化 → 延迟定格 → 相邻帧像素差确认已静止
- `crop-zoom.sh`：裁公式/代码区域并 lanczos 放大
- `verify-code.py`：python/bash/json/js/latex 逐块校验
- 修复：stable 抽帧只覆盖前段（先瘦身到 MAXF 再验证）

## v2.0 — GPU 真正可用（2026-11-19）

- cublas 预检 + 自动挂载 pip 版 CUDA 运行库，缺库直接走 CPU（`int8_float16` 缺库会静默挂死）
- 模型 `auto`：优先用缓存里已完整下载的模型（要求 `model.bin`）
- `transcribe.py` 新增 `--start/--end` 分段转写
- 补齐 README / AGENTS / LICENSE / requirements

## v1.0 — 初版（2026-11-19）

- 高清帧（1920）+ GPU 转写 + 合并稿 + 术语表 + 产物骨架

### 2026-12-17 A1
- fetch 仅创建新 WORK。用 task.py stage WORK DEST 创建暂存目录，选图和补图仅写 STAGE。清理按任务身份、文件元数据和保留标记执行。
- python3 -m unittest discover tests 覆盖原件哈希、冲突、链接、低清、中断、手改与保留。

### 2026-12-17 A2
- 统一解释器，严格区分检查未执行与内容错误，完整解码 JPEG，稳定性比较失败停止。离线测试覆盖缺解释器、ffmpeg、Node、YAML、坏图、语法错误及图注错位。

### 2026-12-17 A3
- plan.py 分离档位、类型、采样和读图预算。测试三档目标、越界、零图访谈及数学稳定帧。

### 2026-12-17 A4
- assemble-notes.sh WORK STAGE 检查正文和附件，通过后写 publication.json 并原子发布。done 必须提供匹配来源与哈希的成品目录。
- 回归两种正文缺图、坏代码、发布后重试、手改保护、队列缺产物及来源冲突。

### 2026-12-17 A5
- webhook 与 CLI 共用跨进程锁，锁内重读、同目录临时文件原子替换。claim 返回稳定 ID，创建 WORK 前传入 VIDEO_NOTES_TASK_ID。
- 验证双进程争抢、删除前序行后按 ID 完成、并发追加 8 条、损坏行拒写及模拟 webhook 投递。

### 2026-12-17 阶段 A 集成回归
- 修复 CPU 入口变量、同名 queue 模块遮蔽、PyAV 版本冲突、转写时间越界及覆盖旧稿。修正 PLAN 和 stable 初始化顺序，抽帧时间戳不齐时拒绝交付。补充未闭合围栏与公式检查、补图依赖检查、裁切拒绝覆盖。
- 90 秒本地合成回归详情见 PHASE-A.md §5，中文 tiny 结果仍有漏识别。

### 2026-12-17 阶段 B 方案
- 新增[单篇质量修改方案](docs/research/PHASE-B.md)，安排中文逐句评测、原帧时间对齐、阅读成本对照及 GPU 和在线实测。本次仅改文档。
- 13 项回归与 5 项离线自检复跑通过。用帧号编码的 10 fps 合成源复测 interval 滤镜，首帧标注 0 秒，实际取自 1.9 秒，纳入待修复用例。

### 2026-12-17 B1 · 先测量
- 新增可选本地诊断、逐句与全篇评分、源帧编号对照。模拟测试覆盖句中缺失、术语误改、重复与静音。详见 README。
- 失败基线。阶段 A 的重复合成音频，90 秒含 13 段完整原文，尾部不足一段未标注。tiny CPU int8、zh、beam 5，基线零输出，关闭 VAD 后出现重复，单加提示也重复，完整句命中均为 0/13。相对完整 13 段参考的 CER 分别为 100%、100%、230.34%，耗时 12.3、12.1、13.4 秒。合成压力样本不用于选型。
- 时间审计按预期退出 1。90 秒 10 fps 抽 20 帧，首帧 1.9 秒标成 0，末帧 77.9 秒标成 76，缺最终配置。真实中文与独立复验、未缓存的 small、GPU、线上样本及跨平台待测。

### 2026-12-17 B2 · 原帧时间
- interval 按分段中点选择原帧，源解码时间基换算到秒，统一从首帧起算。screen 计划改用 interval。stable 记录实际抓帧时间。用 python3 tests/test_timing.py 输出逐帧对照。
- 通过。90 秒测试取满 20 帧，首末为 2.3 和 87.8 秒，20 帧索引误差均为 0。另验 6 秒短片、30000/1001 fps、起点偏移 7 秒与静态画面。授权线上样本匿名访问 852×480，中文标题正常，单集 3574.76 秒，64 帧 / 4 拼图。
- 局限。匿名无站方字幕，480P 小字待核对。未测试 GPU 和其他平台。

### 2026-12-17 B2 · 中文证据复核
- 新增已核对 SRT 导入、争议片段单次重试、原片时间还原、相交重复候选合并和存疑记录。原稿只读。见 SKILL.md 中文证据核对。
- 实测同一授权教程 00:00 和 30:00 起各 90 秒，CPU int8、zh、beam 5、VAD 开、无提示。tiny 首段 Power BI 误识别，第二段把 1384 读作 13814。small 两处与画面或上下文相符。30:05～30:12 局部重试还原到 30:07.1～30:10.7，1384 与 30:08 原画面相符。该项只计数字复核。测试字幕导入、时间还原、重复与拒绝二次重试。
- 未通过整体中文质量验收。缺独立人工逐句参考稿，真实 CER、独立片源复验及 CUDA 对照待测。保留默认模型。

### 2026-12-17 B3 · 分层阅读实验
- 更新教程和任务卡，新增私有 JSONL 存档、区间取回和双版本阅读指标。README 提供调用方式，PHASE-B.md §5 逐项记录 P01～P08。
- 通过。授权 59 分钟教程两版各 14 图，移动后校验与时间查询通过。共读图 9 次。Linux 隔离 HTTP 投递和认领通过。未发布任何真实样本、转写或访问凭据到仓库。
- 未通过或待测。低清无法核对部分菜单与公式。阅读时长、正确率、跨样本质量、GPU、Windows 和 macOS 待验证。

### 2026-12-17 阶段 B 总体反馈
- 汇总截图不可读的用户反馈、匿名画质限制、P01～P08 证据和下一轮验收条件。明确浏览器与大会员均为可选项，匿名和本地素材路径独立可用是下一轮设计目标。
- 仅更新文档。核对相对链接、实验记录与脚本现状，未新增登录或会员实测。

### 2026-12-17 B4 教程复现方案
- 新增[从读者操作结果倒推的实施方案](docs/research/B4-PLAN.md)和[四点试读表](references/b4-reading-trial.md)，区分文件完整、来源画质、文字辨读和独立复现。仅更新文档。
- 复跑 21 项回归、5 项自检均通过。临时合成样本复现 480P 放大后误标 1080P 仍通过检查。真实高清同帧对照与读者实操尚未执行。

### B4.4 高清复测计划
- 新增[高清片源复测与关键操作补全](docs/research/B4-HD-RETEST.md)，分开记录同帧画质、操作补帧与独立试读。核对文档链接、命令参数和 Bash 示例语法。仅更新计划，高清与实操仍待测。

### B4.4.1 账号授权可行性验证计划
- 更新[高清复测计划](docs/research/B4-HD-RETEST.md)，优先验证已有普通账号，分别记录播放器实播、项目解码和字幕结果。保留本地高清独立路径。仅调整文档，未接入账号或验证高清。

### 2026-12-18 B5 Excel 高清标杆计划
- 新增[第三版制作与试读计划](docs/research/B5-EXCEL-BENCHMARK.md)。优先核实工作簿明细展开及加载结果，保留原版，独立试读后再评估通用选帧。仅更新文档，检查本地链接、样本路径与公式引用。

### 2026-12-18 B5 试读与九次读图验证计划
- 新增[后续验证计划](docs/research/B5-VALIDATION.md)，将独立读者试做、已知时间点回放和未知时间点复做分开判定。核对预演评分依据、预算构成与文档链接。本次仅更新计划，未开展实测。

### 2026-12-18 调整 B5.3 至 B6 的执行顺序
- Excel 高清第三版作为用户认可的质量参照。暂缓桌面 Excel 预演和用户试读，保留未测状态。[下一阶段](docs/research/B5-VALIDATION.md)先做九次回放、自主定位与 Linux 新样本复验，用户验证留给合适的新视频。本次只修改计划，核对文档链接和阶段依赖。

### 2026-12-19 B6.3 操作结果选帧计划
- 新增[九次读图内的后续候选实验](docs/research/B6.3-RESULT-FRAMES.md)，规定未参与选参的新片、同片对照、逐项判分和停止条件。核对历史成绩、预算与文档链接。本次仅修改计划，未更改默认流程或运行新实验。

### 2026-12-19 项目记忆与 B6.3 执行交接
- 新增[项目状态](PROJECT-STATUS.md)与[长期决策](docs/design/DECISIONS.md)，在 README 和 AGENTS 设置入口，修正 Linux 回归命令。补充 [B6.3](docs/research/B6.3-RESULT-FRAMES.md) 的输入输出、弃选规则、测试与隔离制作说明。
- 文档交接基线为 34 个回归、5 项自检与 167 条历史归档校验通过。候选脚本和真实新片对照尚未实施。

### 2026-12-19 B6.3 首片对照准备
- 新增[首片对照清单](docs/research/B6.3-FIRST-TRIAL.md)，同步交接入口，明确封存、两组预算、逐项归因与复验条件。核对脚本摘要、七组记录和历史归档。仅更新文档，未执行新片对照。

### 2026-12-19 v4.0 产品化立项
- 新增 [v4.0 开发计划](docs/design/V4-PLAN.md)。同步项目状态、长期决策、AGENTS、产品与架构入口。首项为逐图元数据缺失回归。暂停 B6.3 后续实验，保留原始成绩和普通预算。
- 本次仅更新开发文档。基线 41 项测试、5 项自检通过，核对交接命令与链接。未实施 v4.0 功能。
