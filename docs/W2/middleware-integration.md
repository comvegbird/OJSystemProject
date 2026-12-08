# W2 中间件联调

业务请求走 Spring Boot。MySQL 持有正式结果，Redis 持有可重建的版本化状态和限流计数，MongoDB 持有提交诊断，RabbitMQ 分发异步判题事件。部署环境及账号由 Compose 和环境变量配置，测试环境使用独立数据库和消息队列。 [部署与复验命令](deployment-guide.md)

| 依赖 | 业务使用和故障表现 | 合同与验证 |
| --- | --- | --- |
| MySQL | 提交、判题任务和执行事件同事务写入。教学权限及正式判定基于关系数据。不可写时新提交失败。 | [数据设计](database-design.md) · [Maven 真实服务日志](evidence/business-recheck-2026-12-06/maven-verify.log) |
| Redis | 读取运行进度，版本比较防止乱序覆盖。丢失状态可由 MySQL 回填。限流窗口内超限返回 429，限流不可用时提交返回 503。 | [Key 及 TTL](redis-key-design.md) · [学生交互](student-ui.md) |
| MongoDB | 每次提交至多一份当前诊断。诊断不可用时保留正式结果，学生和教师只能读取经角色筛选的诊断。 | [集合与索引](mongodb-schema.md) · [诊断 API](api-contract.md) |
| RabbitMQ | Outbox 发布后等待 Broker Confirm，Worker 消费后 ACK。重复交付、故障补发及死信已有实测。 | [队列拓扑](rabbitmq-design.md) · [异步可靠性报告](async-reliability-report.md) |

本轮仅重验业务闭环和独立集成用例。原生 Linux 及全员现场验收见 Issue #7 的本地复核。 [本轮真实业务结果](test-report.md#三端补充复验) · [待验收条件](acceptance-issue-7.md#三端补齐后的本地复核)
