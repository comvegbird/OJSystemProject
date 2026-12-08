# M8 产品整体验收

2026-12-06 在独立实验分支 rcf_w2、基线 2d58c0a 上完成本机验收。Windows Docker Desktop 提供 Linux 容器，浏览器为 Google Chrome 158.0.8127.108。使用独立项目 ojm8-20261206 及 ojm8-linux-check，回环端口分别为 28208、28209。原有工作区和阶段报告作为基线，本轮未重跑大规模并发。 [历史阶段索引](test-report.md) · [原始需求](../A-需求与验收/OJ_第1周_需求与验收包_A.docx) · [三端联调矩阵](business-integration.md)

## 真实端到端流程

| 检查 | 实测结果 | 证据 |
| --- | --- | --- |
| 创建账号和课程 | 管理员在 Chrome 创建测试学生，创建「算法设计与分析 M8」并分配任课教师。 | [账号](evidence/m8-2026-12-06/product/admin-users.png) · [课程](evidence/m8-2026-12-06/product/admin-course.png) |
| 教师录题与发布作业 | 教师从表单创建二分查找班级题，分别保存公开样例和隐藏测试。发布作业 #4 后，本班学生从作业列表进入题目。草稿对学生为 404，另一个班的学生直查作业或班级题返回 403。 | [学生作业](evidence/m8-2026-12-06/product/student-assignment.png) · [浏览器与接口日志](evidence/m8-2026-12-06/product/browser.log) |
| 提交、订正与学情 | 提交 #7 得到 WA，#8 得到 AC。教师看到完成 1/1、正式提交 2 条，候选列表只包含 #8。更新 UI 后重跑了两题两人的故事，作业 #5 完成 1/2、50%，产生 WA、AC、AC，课后练习不计正式统计。 | [WA](evidence/m8-2026-12-06/product/student-wa.png) · [AC](evidence/m8-2026-12-06/product/student-ac.png) · [更新后的统计](evidence/m8-2026-12-06/after/workspaces/teacher-progress.png) |
| 题解发布、读取与撤回 | 教师发布自写 V1 题解 #1。学生截止前直读为 404，截止后从题面进入并可见代码及复杂度，班外仍为 404。撤回后原链接为 404。更新界面后重跑私有候选、版本、发布时钟、同题多解和作用域权限。 | [教师发布](evidence/m8-2026-12-06/product/teacher-solutions.png) · [学生查看](evidence/m8-2026-12-06/product/student-solution.png) · [撤回](evidence/m8-2026-12-06/product/student-withdrawn.png) · [新版回归](evidence/m8-2026-12-06/after/regression.log) |
| AI、推荐与反馈 | 学生主动分析 #7。真实模型指出闭区间漏查末项，学生点开推荐题并提交 #19 AC。其他学生读提交、诊断及报告返回 403，任课教师无权读学生 AI 报告。六个算法样例各有真实判题和报告。 | [报告与 AC 反馈](evidence/m8-2026-12-06/product/student-feedback.png) · [AI 质量与费用](m8-ai-quality-report.md) |
| 隐藏题与推荐 | 推荐题改为隐藏后直读 404，已经生成的报告不再返回该推荐。已发布作业的原题改为隐藏后，成员直读题目、读错题和继续提交均为 404。两个测试均通过正常教师 API 恢复原可见性。 | [隐藏推荐](evidence/m8-2026-12-06/product/browser.log) · [隐藏作业题](evidence/m8-2026-12-06/after/model-fault-and-cleanup.log) |
| 持久化 | 停后端并重启同项目 MySQL。关闭 AI、移除运行容器的密钥后，仍可读正式统计、已撤回状态、原报告和反馈 #19。新提交 #20、#21 都为 AC。更新版报告断言知识点标题只显示一次，摘要为正文，二分差异正确标记增删各一行。 | [重启日志](evidence/m8-2026-12-06/after/restart.log) · [更新版检查](evidence/m8-2026-12-06/after/cached-report-final.log) · [更新版截图](evidence/m8-2026-12-06/after/restart/04-after-restart.png) |
| AI 上游异常、资源回收 | 本机故障夹具仅返回 HTTP 503，报告显示重试，后续 #31 由真实 Worker 判为 AC。Docker 事件按 ID 匹配 4 个沙箱和 4 个 /work 匿名卷销毁，无该项目遗留沙箱。故障测试未增加真实 DeepSeek 调用。 | [故障和清理日志](evidence/m8-2026-12-06/after/model-fault-and-cleanup.log) · [故障截图](evidence/m8-2026-12-06/after/model-http-503.png) |
| 本机部署及备份恢复 | Linux 覆盖配置启动 6 个服务，只有后端绑定回环。RabbitMQ 独立运行账号有一个消费者。真实提交 #1 AC，种子管理员更替后禁用四个种子账号。MySQL 和 MongoDB 备份恢复到同实例的隔离库，核对 V1–V6、AC、诊断及其唯一索引。RabbitMQ 定义导出，服务恢复就绪。MySQL 加长停止等待后在 Compose 有序停机中以 0 退出。 | [启动](evidence/m8-2026-12-06/linux/startup.log) · [判题与管理员](evidence/m8-2026-12-06/linux/browser.log) · [恢复](evidence/m8-2026-12-06/linux/backup-restore.log) · [停机](evidence/m8-2026-12-06/linux/shutdown.log) · [部署清单](m8-linux-deployment.md) |

## 用户故事验收

Java 21 Maven Surefire 13 项通过，失败、错误和跳过均为 0。首次离线运行缺少依赖，按仓库镜像源获取后复跑通过。Chrome 学生专项通过 PENDING → RUNNING → AC、导航停止轮询、刷新续查、终态停轮询、真实练习 WA、390 px 布局及 401 会话恢复。状态筛选定位器随表格可访问名称改为精确定位。 [Maven](evidence/m8-2026-12-06/after/maven-test.log) · [学生专项](evidence/m8-2026-12-06/after/student-regression.log)

| 原始故事 | 本机结论与边界 |
| --- | --- |
| W1 US-01 教师录题发布 | 通过当前 W2 班级题录入和公开题录入。W1 原始包的 C++17、隐藏测试必填及题目草稿独立发布为早期口径，当前使用 Python、题目可见范围和独立作业发布。 |
| W1 US-02 学生提交判题 | 通过 WA、AC、唯一编号、异步状态及刷新恢复。学生只收到公开诊断，遵循当前隐私口径。 |
| W1 US-03 学生历史 | 通过本人历史、代码、诊断与他人访问 403。 |
| W2 建班、作业、完成率 | 通过双班隔离、截止前后、两题完成率和提交筛选。教师将学生加入班级。 |
| W3 错题、AI、站内复练 | 通过对照订正、真实报告、推荐练习和学习反馈。历史多次失败及重开沿用 W3 专项证据。 |
| W3–W4 教师题解参考库 | 通过版本、开放、发布与撤回。四周分工表中的学生发帖与管理员违规下架原因审计仍是范围差距，由团队决定验收口径。 |

以上为实验分支本机记录。组员正式分支的归属及交付以各负责人确认和全员现场验收为准。

## 复现入口

Chrome 自动化使用已安装的 Google Chrome 与 Python Playwright。审计脚本用已知业务 ID 在 1430 px 与 390 px 采集真实页面。完整产品脚本应使用全新隔离项目和新数据卷，模型预算在 Compose 中设为 6 次、0 重试，代码为合成题。完成后关掉 AI 并移除容器密钥，再用同脚本的 --restart 模式复验缓存及真实判题。 [UI 审计脚本](../../deploy/audit-m8-ui.py) · [场景脚本](../../deploy/verify-m8-product.py) · [六题夹具](../../deploy/m8-algorithm-cases.py) · [AI 配置做法](ai-mistakes-test-report.md#真实-deepseek)
