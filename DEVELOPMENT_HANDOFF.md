# OJ 开发交接

## rcf_w2 学生端工作区改动与仪表盘合并（2026-12-11 至 12-12）

分支 `rcf_w2` 上的做题体验、三端深色主题与字体、错题本统计，以及与 `ui/student-dashboard-refresh` 的合并。改动清单、合并取舍、验证范围与已知缺口见 [rcf_w2 改动说明](docs/W2/rcf-w2-change-notes.md)。合并后起栈需要在 `.env` 里配置至少 32 位的 `JUDGE_SERVICE_TOKEN`，整套浏览器回归尚未在合并后重跑。

## M8 产品质量与整体验收

2026-12-06 在实验工作树 OJsystem-rcf_w2 完成。分支 rcf_w2，基线 2d58c0a。产出保存在本地实验工作树，团队正式分支、远端和现场签认仍由相应负责人处理。恢复包位于 `C:\Users\34967\Documents\ChatGPT\软件工程\checkpoints\rcf_w2-before-m8-20261206-205844.zip`。其中记录基线和当时的 Git 状态，working-tree 保存开始前的跟踪及未忽略文件。SHA-256 为 `9697ffc50f56a148a3bcc716640bad3bc04f1d937858b0d1f1c7d24fdbeba8d5`。可解压到新目录审查，密钥环境按本机私有配置恢复。

| 交付项 | 入口 |
| --- | --- |
| 三端 UI 与真实 Chrome 截图 | [缺陷、修复及截图](docs/W2/m8-ui-audit.md) |
| 六个算法案例与六次 DeepSeek 调用 | [预设评分](docs/W2/m8-ai-rubric.md) · [真实报告、用量与实际判定](docs/W2/m8-ai-quality-report.md) |
| 产品 E2E 与用户故事 | [本机验收报告](docs/W2/m8-product-acceptance.md) |
| 服务器部署准备 | [Linux 部署及备份恢复](docs/W2/m8-linux-deployment.md) · [拓扑](docs/W2/judge-architecture.md) |

### 六人代码交接

| 成员 | 代码与材料 | 核对及签认 |
| --- | --- | --- |
| A | 教师和管理员工作区在 frontend/teacher 和 frontend/admin。用户故事、截图及全流程在 M8 报告。 | 按录题、作业、统计和题解开放脚本组织现场验收。确认学生代码对外发送及发布授权，补充原需求中学生发帖与管理员违规下架的团队决定。 |
| B | V1–V6、参考库和 AI 审计表、MySQL 与 MongoDB 备份恢复。 | 在脱敏 W1 历史库上验证映射、权属、外键及版本回滚，签认可恢复记录。 |
| C | API 契约、教师和学生权限、题解版本、模型校验与缓存。 | 核对题目隐藏、班级隔离、撤回及去权规则，确认通过型题解应绑定的正式 AC 证据。 |
| D | frontend/shared 的通用样式和代码显示，frontend/student 的编辑器、错题和反馈，Chrome 布局审计。 | 复演桌面和窄屏，检查草稿、轮询、空数据与重试，核对同一个知识点聚合。 |
| E | Judge Worker、六类算法夹具、M8 的真实报告与资源回收日志。 | 复核课程判题与 AI 错因、出站白名单、预算和无模型时继续判题。 |
| F | Compose、部署环境样例、M8 浏览器回归与备份恢复记录。 | 在原生 Linux 执行就绪、限制、TLS 及恢复检查，负责 CNB Issue 远端同步和全员现场复演。 |

本机 M8 待办包括 W1 完整历史数据库迁移及回滚、学生代码发布授权、优秀题解 AC 证据规则、CNB Issue 远端同步、原生 Linux 实测和全员现场验收。另保留已识别的学生发帖及管理员违规下架原因审计范围差距。上述事项留给正式版本验收。

## W3 AI 错题本阶段记录

当前工作树为 `OJsystem-rcf_w2`，分支 `rcf_w2`，基线提交 `2d58c0a`。本轮在已有未提交的 W2 业务改动上继续开发。W2 的三端业务、判题回归与优秀题解交接见 [业务交接](docs/W2/business-handoff.md) · [收尾交接](docs/W2/closeout-handoff.md) · [题解参考库](docs/W2/reference-solutions-design.md)。

开始前已创建本地检查点 `C:\Users\34967\Documents\ChatGPT\软件工程\checkpoints\rcf_w2-before-ai-20261206-202207.zip`。其中 `checkpoint.json` 记录 Git HEAD、分支和文件清单状态，`working-tree/` 包含当时的已跟踪文件及未忽略的本地改动。需要回看时解压到单独目录。SHA-256 为 `17d033057c9bb347a69a5baf463bc05d2f0f66371bcd59463b52ca027cae30d7`。

## 本轮入口

- 学生端从「智能错题本」进入 `/ui/#mistakes`。正式判题和本人公开题练习都会纳入按题聚合，AC 与错误按提交时间和 ID 确定订正状态。学生可以点选历史错误，比较后续第一条 AC，再手动请求分析。 [实现与时序图](docs/W2/ai-mistakes.md)
- 本轮新增 Flyway V6 和学生专用错题 API。DeepSeek 只由后端调用，本机通过项目根目录的 `.env` 或进程环境注入 `AI_API_KEY`。 [数据库设计](docs/W2/database-design.md) · [接口](docs/W2/api-contract.md)
- Chrome、真实判题和 DeepSeek 关键链路均已验收。在专用开发库中实际调用 `deepseek-flash` 一次。报告和推荐练习 AC 在 MySQL 与后端重启后仍可读取。验收项目重启时停用 AI 并移除了容器中的验收密钥。 [本轮测试报告与证据](docs/W2/ai-mistakes-test-report.md)

## 分工与待办

| 成员 | 接手内容 |
| --- | --- |
| A | 组织学生端现场复演。确认真实学生代码出站处理、供应商留存政策和学生题解发布授权。 |
| B | 核对 V6 的历史提交归集、报告和审计表备份与恢复。配合脱敏 W1 历史库迁移。 |
| C | 维护学生接口授权、模型结果 Schema、缓存和调用预算。 |
| D | 维护错题本学生 UI、错误代码与 AC 对照、分析失败和练习反馈页面。 |
| E | 维护正式判题与公开诊断的字段白名单。已用本地开发账号和种子题完成真实模型关键验收。 |
| F | 复验原生 Linux 部署和全员现场验收，维护浏览器、数据库重启证据及成本对账。 |

W1 完整历史迁移、原生 Linux 部署复验、全员现场验收与学生代码发布授权均继续待办。CNB API 写入授权尚未恢复，本轮记录在本地。 [既有 Issue 验收记录](docs/W2/acceptance-issue-7.md)
