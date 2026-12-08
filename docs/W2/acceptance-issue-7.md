# W2 Issue #7 验收记录

初次核对日期为 2026-12-05，代码基线为实验分支提交 `2d58c0a`。2026-12-06 在本机 Docker Desktop 补验判题链路与沙箱限制，修复了 `/work` 匿名卷的创建方式。其余结论沿用阶段 4、5、6 的真实运行记录。 [本机实测报告](docker-desktop-judge-report.md)

同日补测的异步可靠性覆盖队列持久化、依赖停机、重复消息、Worker 恢复、闲置沙箱清理和基础并发。[异步判题与并发实测](async-reliability-report.md) · [Issue #7 原文](https://cnb.cool/2024150007/OJsystem/-/issues/7)

收尾验收使用 `rcf_w2` 隔离工作区的真实服务。多发布者接管、Confirm 故障窗、1/2/4/8 Worker 的固定负载和两题完成率均已有新证据。教师和管理员页面按当前分支交付范围验收。[收尾报告](closeout-report.md) · [三端联调清单](business-integration.md)

| Issue #7 条目 | 结论 | 实际证据 |
| --- | --- | --- |
| Spring Boot Maven 工程运行，测试位于 src/test/java | 通过 | 阶段 6 Surefire 和 Failsafe 共 11 项通过，[日志](evidence/stage6-cnb-2026-12-05.log)。 |
| MySQL、Redis、MongoDB、RabbitMQ 正常运行 | 通过 | 阶段 6 四服务健康，记录了版本、真实数据及队列状态，[日志](evidence/stage6-cnb-2026-12-05.log)。 |
| Docker Compose 环境可复现 | 通过 | 阶段 6 隔离项目完成构建、启动和后端重启，[日志](evidence/stage6-cnb-2026-12-05.log)和[部署说明](deployment-guide.md)。 |
| 教师管理章节与知识点 | 部分完成 | 创建、查询和题目关联已实测，编辑和教师工作区待交付。[联调清单](business-integration.md) |
| 教师管理班级及学生 | 部分完成 | 创建班级、添加、重复添加、移除和重新加入已实测，班级编辑和教师工作区待交付。[联调清单](business-integration.md) |
| 教师发布章节作业 | API 通过 | 教师创建草稿后发布，学生在实际页面可访问。教师工作区待交付。[联调日志](evidence/closeout-2026-12-06/business.log) |
| 学生查看作业并提交代码 | 通过 | 阶段 5 Chromium 中真实作业提交从 PENDING 经 RUNNING 到 AC，[日志](evidence/stage5-chromium-2026-12-05.log)。 |
| 教师查看真实学情统计 | API 通过 | 两题作业修复后为 1/2，重复 AC、部分完成、移出班级均已回归。统计页面仍待交付。[回归日志](evidence/closeout-2026-12-06/statistics-after.log) |
| Redis 实际缓存判题状态 | 通过 | 阶段 6 实测 Redis 中提交 #2 为 AC、版本 2，带 TTL，[日志](evidence/stage6-cnb-2026-12-05.log)。 |
| Redis 学生提交限流 | 通过 | 阶段 6 并发计数及 429，阶段 5 浏览器收到真实 429 和 Retry-After，[阶段 6 日志](evidence/stage6-cnb-2026-12-05.log)、[阶段 5 日志](evidence/stage5-chromium-2026-12-05.log)。 |
| 缓存失效后回退 MySQL | 通过 | 阶段 6 TTL 过期后回填，停 Redis 后正式 AC 仍可读，[日志](evidence/stage6-cnb-2026-12-05.log)。 |
| 旧缓存不会覆盖最终结果 | 通过 | 阶段 6 真实 Redis 低版本写入与最终 AC 对照，[测试用例](../../backend/src/test/java/com/oj/integration/RealStackIT.java)和[报告](test-report.md)。 |
| MongoDB 保存真实判题诊断 | 通过 | 阶段 6 真实 Worker 的 AC 诊断包含测试点，[日志](evidence/stage6-cnb-2026-12-05.log)。 |
| MongoDB 支持嵌套文档查询 | 通过 | 阶段 6 查询诊断并读取测试点嵌套数组，[日志](evidence/stage6-cnb-2026-12-05.log)。 |
| MongoDB 重复写入幂等 | 通过 | 阶段 6 对真实诊断重复写入并检查唯一索引和文档数，[报告](test-report.md)。 |
| 诊断异常不影响正式结果 | 通过 | 阶段 4 暂停 MongoDB 后正式 AC 保留并补偿，阶段 5 浏览器实测诊断暂缺，[阶段 4 日志](evidence/stage4-cnb-2026-12-04.log)、[阶段 5 日志](evidence/stage5-chromium-2026-12-05.log)。 |
| RabbitMQ 实际发布与 Worker 消费 | 通过 | 阶段 6 验证 Confirm 和 ACK。本机验证 ready 及未 ACK 持久消息跨重启，恢复后判完。[阶段 6 日志](evidence/stage6-cnb-2026-12-05.log) · [本机复测](evidence/reliability-2026-12-06/faults-retest.log) |
| RabbitMQ 发布失败补发 | 通过 | 本机停机、不可路由时 Outbox 保持 PENDING，恢复后 SENT。[本机日志](evidence/reliability-2026-12-06/faults.log) |
| RabbitMQ 消费重复幂等 | 通过 | 本机运行中和终态后的重复交付都经过 Worker 和 ACK，正式结果及诊断事件保持一致。[本机日志](evidence/reliability-2026-12-06/faults.log) |
| 有限重试与死信 | 通过 | 本机三次执行失败后为 SYSTEM_ERROR，并进入真实 DLQ。[本机复测](evidence/reliability-2026-12-06/faults-retest.log) |
| AC、WA、TLE、MLE、RE、CE | 通过 | 本机通过学生 API 提交真实 Python 程序，核对六种状态及 MySQL、Redis、MongoDB 记录。 [端到端日志](evidence/desktop-judge-e2e-2026-12-06.log) |
| Docker 执行资源限制正常 | 通过 | 本机判题容器实际触发 CPU 节流、64 MiB cgroup OOM 和 32 个任务的创建上限，另验证了 1,000 ms 超时和输出上限。 [沙箱日志](evidence/desktop-judge-sandbox-2026-12-06.log) |
| 判题隔离与清理 | 通过所列用例 | 实测网络连接阻断、文件读写权限、非 root、seccomp 拒绝及判题容器、匿名卷和临时文件清理。 [本机实测报告](docker-desktop-judge-report.md) |
| 第一周回归 | 核心场景通过 | 阶段 6 回归登录、题库、提交、历史和权限。W1 用户管理及全站提交管理 API 本轮实查返回 404，完整迁移待验收。[报告](test-report.md) · [联调日志](evidence/closeout-2026-12-06/business.log) |
| MySQL、Redis、MongoDB、RabbitMQ 集成测试 | 通过 | 阶段 6 使用真实服务的 Failsafe 测试通过，[报告](test-report.md)。 |
| 完整教学链路冒烟 | 学生浏览器与教学 API 通过，三端界面待验收 | 教师 API 建题和发布，学生浏览器提交和查看历史，教师按编号查看详情和统计。作业提交列表 API 及教师、管理员界面尚缺。[业务清单](business-integration.md) |
| 真实测试报告 | 通过 | [阶段 6 报告](test-report.md)、[Maven 用例](evidence/stage6-maven-cases-2026-12-05.tsv)、[JaCoCo CSV](evidence/stage6-jacoco-2026-12-05.csv)。 |
| P1 基础性能测试 | 单机实测通过 | 已有 10/30/50/100 并发证据。本轮固定每档 60 条提交，测试 1/2/4/8 Worker，共 240 条一致。保留分段计时与容器事件。[诊断报告](judge-performance-report.md) |
| 多发布者接管 | 本机隔离实测通过 | 两个发布者分别暂停在领取后和 Confirm 后，第三个发布者持续发布新事件，并于数据库租约到期后接管两个事件。[故障日志](evidence/closeout-2026-12-06/publishers.log) |
| RabbitMQ Confirm 后、标记前发布者退出 | 本机隔离实测通过 | 确认已进入 Broker 且 MySQL 仍是 `SENDING` 后强停。恢复后出现一次预期重复，4 次发布及 ACK 对应 3 个正式结果，各任务执行一次。[故障日志](evidence/closeout-2026-12-06/publishers.log) · [Worker 日志](evidence/closeout-2026-12-06/publishers/workers.log) |
| 有界稳态压力测试 | 本机隔离实测通过 | 双 Worker 约 15 分钟，450 条 AC、450 次 ACK，1,350 个沙箱与匿名卷全部回收。后端内存中位数前后为 391.6/473.9 MiB，后半程约 468–474 MiB，长期 JVM 内存待延长观测。[稳态结果](closeout-report.md#稳态压力与资源回收) |
| 原生 Linux 部署复验 | 待完成 | 当前证据为 Docker Desktop Linux VM，仍需目标主机实测 cgroup 与匿名卷。 |
| 全员现场验收 | 待完成 | 需要各成员正式交付及现场签核。 |

Issue #1、#3、#5 的关联场景已有 MySQL 停机期间的消息重投和结果恢复、Redis 停机期间的 503 与读回退、Worker 强停后的闲置沙箱及匿名卷回收。历史业务库迁移仍待在专用副本实测。Issue #5 的提交详情目前仍依赖 MySQL 读取正式状态，Redis 提供运行进度和状态缓存。[关联验收证据](async-reliability-report.md)

收尾基线时，教师发布和学生同题多解仍待实现。后续逐项结果见本页的本地复核表。[三端联调清单](business-integration.md)

CNB Issue #7 正文已更新并回读核对，共 39 项勾选、9 项待办，Issue 保持 Open。教师 API 通过范围及三端缺项在远端正文中注明。[更新记录](evidence/closeout-2026-12-06/issue-7-update.log) · [回读快照](evidence/closeout-2026-12-06/issue-7-after.json)

## 三端补齐后的本地复核

上方表格保留补齐三端前的验收状态。以此前回读的 39 勾选、9 待办为基线，逐项核对后有 6 项具备本机证据，3 项仍待完成。匿名 API 返回 401，本轮浏览器也未取得可用的 CNB 写入会话。本地勾选稿仅更新 6 个已验收条目，等待同步。 [历史回读](evidence/closeout-2026-12-06/issue-7-after.json) · [待同步勾选稿](evidence/reference-solutions-2026-12-06/issue-7-checklist-proposed.md)

| 原待办 | 现状 | 下一个验收条件 |
| --- | --- | --- |
| 教师管理课程章节及知识点 | 本地通过 | 页面完成新建、编辑与题目关联，留有联调和截图。 |
| 教师管理班级及学生 | 本地通过 | 页面完成建班、改名和加人，实库回归覆盖成员移除、重复添加及权限。 |
| 第一周回归测试通过 | 公开题录入、自主 WA → AC 历史、旧密码登录和管理权限本地通过，完整迁移部分完成 | B/F 用脱敏历史库验收表映射和回滚，A/C/F 确认排行榜、批量/文档录题和旧前端兼容的迁移范围。 |
| 完整教学链路冒烟 | 本地通过 | Chrome 三端完成作业 #8 全链路，双题完成率 1/2、50%，班外和跨角色访问按约拒绝。 |
| 教师发布优秀题解 | 本机通过教师自写发布 | 同题两份策略在 Chrome 发布，候选筛选、来源隔离、版本、开放时间和撤回已验证。学生代码授权及通过型证据仍按产品待定记录。 [教师题解与版本证据](test-report.md#优秀题解真实验收) |
| 学生查看多份优秀题解 | 本机通过 | 班内同一题查看两份发布版本并访问各自详情，截止前、班外、撤回和猜 ID 均经实测校验，后端和 MySQL 重启后复查通过。 [浏览器和持久化证据](test-report.md#优秀题解真实验收) |
| AI 错题分析数据准备 | 本机通过 | 新样本包括真实 WA #1、后续 AC #2、公开诊断和同知识点授权练习，并已通过 Schema 校验。 [AI 数据复核](ai-error-input-design.md#真实数据复核) |
| 原生 Linux 目标部署复验 | 尚未验证 | E/F 提供目标主机与访问权限，在原生 Docker Engine 上重复资源限制、隔离、清理和依赖恢复用例。 |
| 全员现场验收 | 尚未验证 | A 组织各角色组员使用正式交付环境复演并签核。 |

历史库迁移仍需 B/F 提供脱敏专用副本，复核账号、权限归属、题目、提交和诊断映射，并演练备份回退。新迁移测试通过 W2 测试库的 V4 → V5。 [三端功能矩阵](business-integration.md) · [本轮测试报告](test-report.md#优秀题解真实验收)
