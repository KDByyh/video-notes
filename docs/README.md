# video-notes 文档

[项目首页](../README.md) · [命令行手册](cli.md) · [安装与迁移](../INSTALL.md) · [变更记录](../CHANGELOG.md)

## 使用

| 想做的事 | 从这里开始 |
| --- | --- |
| 首次使用 | [免安装图文示例](../examples/illustrated/README.md) · [源码安装](cli.md#从源码安装) · [临时检索](cli.md#在临时库检索-nat) |
| 让智能体制作第一篇 | [技能入口](../SKILL.md) → [素材准备和发布](../references/production.md) → [画质核对](../references/quality.md) |
| 选择正文和图片 | [写作模板](../references/summary-template.md) · [抽帧预设](../references/presets.md) · [字幕与转写](../references/speech.md) |
| 分批处理收藏的视频 | [投递、认领和恢复](../references/queue.md) |
| 导入旧稿和记录进度 | [旧稿来源](cli.md#来源标识与旧稿预览) · [索引与学习记录](../references/library.md) |
| 对照多篇笔记 | [单篇追问](../references/followup.md) · [比较与学习路线](../references/synthesis.md) |
| 按概念串读 | [家庭网络示例](../examples/home-network/开始阅读.md) · [导出练习](../examples/obsidian/Vault) · [Obsidian 导出与知识卡片](../references/obsidian.md) |

## 开发与贡献

[仓库规则与测试](../AGENTS.md) · [当前状态](../PROJECT-STATUS.md) · [需求](design/PRD.md) · [架构](design/ARCHITECTURE.md) · [长期决策](design/DECISIONS.md) · [v4 计划](design/V4-PLAN.md)

运行时指南在 [references](../references/)，脚本在 [scripts](../scripts/)，可选投递服务在 [webhook](../webhook/)。[测试](../tests/)使用隔离样本。构建、安装和审计见 [package.py](../package.py) 与 [release.py](../release.py)。

## 发布与验收

以下文档对应各自版本。当前源码的使用方法以技能入口和安装指南为准。

- **RC4 dev1**　[变更、迁移与复验](releases/RC4-DEV1.md) · [核验已导出的阅读库](../references/obsidian.md#核验已导出的阅读库)
- **RC3**　[Linux 试用](releases/RC3-TRIAL.md) · [已知限制](releases/RC3-LIMITS.md) · [反馈模板](releases/RC3-FEEDBACK.md) · [安全整改](releases/V4.5-SECURITY.md)
- **RC2**　[审计](releases/V4.5-CLOSE.md) · [限制](releases/RC2-LIMITS.md) · [平台复验](releases/RC2-PLATFORM.md) · [试读准备](releases/V4.5-READY.md)
- **RC1 与早期验收**　[实片与成本](releases/V4.5-RC1.md) · [运行环境](releases/V4.5-ENV.md) · [隔离安装与迁移](releases/V4.5-ACCEPTANCE.md)

## 实验档案

历史实验记录包含未采用的方案和未通过的样本。部分原始素材仅保存在本地。

- [早期性能样本](research/performance.md) · [原件保护](research/PHASE-A.md) · [单篇质量计划](research/PHASE-B.md) · [反馈](research/PHASE-B-FEEDBACK.md)
- **B4**　[教程复现](research/B4-PLAN.md) · [Excel 复查](research/B4-RESULTS.md) · [高清片源复测](research/B4-HD-RETEST.md) · [结果](research/B4-HD-RESULTS.md)
- **B5**　[Excel 高清样本](research/B5-EXCEL-BENCHMARK.md) · [制作成本与跨片验证](research/B5-VALIDATION.md)
- **B6.3**　[首片对照](research/B6.3-FIRST-TRIAL.md) · [结果帧实验](research/B6.3-RESULT-FRAMES.md)
