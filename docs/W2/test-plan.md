# W2 测试计划

阶段 6 对应 CNB Issue #2。测试分为 Maven 常规测试、Maven 真实服务集成测试、打包部署后冒烟。阶段 4 和阶段 5 的专项故障、判题资源和 Chromium 场景保留原始记录，阶段 6 集中复验 W1 核心接口、教学流程、中间件契约和重启持久化。

| 层级 | 执行方式 | 主要检查 |
| --- | --- | --- |
| 常规测试 | Surefire，JUnit 5、Mockito、MockMvc | 登录校验、账号状态、JWT、错误包封。 |
| 真实服务集成 | Failsafe，Spring Boot Test、真实登录令牌和 MockMvc | W1 接口回归、教师教学链路、MySQL 和 Flyway、Redis 原子限流与回填、MongoDB 文档、RabbitMQ 消费确认与幂等。 |
| 部署验收 | Compose 打包镜像、独立 Docker Worker | 教学作业 WA → AC → WA、教师统计、重启后 MySQL 和 MongoDB 数据可读。 |

验收必须使用隔离 Compose 项目、专用 MySQL 测试库和 MongoDB 测试库。Flyway 升级测试使用独立的 `oj_w2_migration_test` 数据库，清理范围限于该库。每个业务用例创建独立账号或班级等测试记录；用例之间无需指定运行顺序。

阶段 6 生成 Maven Surefire、Failsafe 报告及 JaCoCo 行覆盖率。阶段 7 的全体验收在本阶段之后执行。基础性能测试、优秀题解及 AI 分析属于 P1。

[测试用例](test-cases.md) · [测试报告](test-report.md) · [部署与复现](deployment-guide.md)
