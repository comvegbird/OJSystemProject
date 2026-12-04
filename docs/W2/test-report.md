# W2 阶段 6 测试报告

2026-12-05（UTC+8）在 CNB 的 `ojw2stage6-real` 隔离项目实测。环境使用 Java 21、Docker 29.9.2-2、Compose v5.6.1、MySQL 8.0.46、Redis 7.4.12、MongoDB 7.0.48、RabbitMQ 3.13.7 和真实 Docker 判题 Worker。

| 测试套件 | 通过 | 失败 | 错误 | 跳过 |
| --- | ---: | ---: | ---: | ---: |
| Surefire 常规测试 | 6 | 0 | 0 | 0 |
| Failsafe 真实服务集成测试 | 5 | 0 | 0 | 0 |
| 合计 | 11 | 0 | 0 | 0 |

JaCoCo 0.8.16 行覆盖率为 **87.4%（774 / 886）**。业务服务包 89.6%，控制器 77.2%，Redis 90.0%，MongoDB 76.3%，Outbox 82.4%。[Maven 用例结果](evidence/stage6-maven-cases-2026-12-05.tsv) · [JaCoCo 原始 CSV](evidence/stage6-jacoco-2026-12-05.csv)

| 范围 | 实际结果 |
| --- | --- |
| W2F-01 至 W2F-04 | 登录、错误包封、W1 题库与历史、章节知识点、班级约束、作业截止与跨班权限通过。 |
| W2F-05 | 作业 #2 的提交 #1、#2、#3 得到 WA、AC、WA。个人完成状态保持 AC，教师统计为 1 人通过和 3 次提交。 |
| W2F-06 | 独立 MySQL 测试库 V1 → V3 保留已写入的题目，回滚用例的提交、任务、Outbox 及缓存均无残留。 |
| W2F-07、W2F-08 | 真实 Redis 并发计数为 1 至 10，API 返回 429 与 `Retry-After`，TTL 过期后重置；正式 AC 在缓存缺失时回填。 |
| W2F-09、W2F-10 | RabbitMQ 确认发布并增加消费 ACK，重复消息不改动结果。真实 AC 的 MongoDB 诊断重复回写仍为一份，学生只看到公开样例。 |
| W2F-11 | 打包后端重启后，提交 #1、#2、诊断和教师统计仍可查。双 Worker 的提交 #7、#8 同时处于 RUNNING，最终均为 AC。Redis 停机时就绪探针返回 503，查询仍从 MySQL 返回正式 AC。 |

[CNB 测试日志](evidence/stage6-cnb-2026-12-05.log) · [中间件运行输出截图](evidence/stage6-runtime-2026-12-05.png)

## 问题闭环

| 范围 | 发现与修复 |
| --- | --- |
| C 后端 | 补齐教师按实际作业班级读取提交与诊断的权限、知识点关联接口及非法作业校验。 |
| B/C 数据与接口 | 补上 Redis 缓存未命中回填，使用 Redis 原子写入保护并发状态，并给部署提供独立就绪端点。 |
| F 部署 | 首次 Maven 验证成功，打包后冒烟因脚本参数拼接中断。修正后沿用同一测试项目和数据，只续跑后端重启、并行判题和故障回退。 |

RabbitMQ 暂停、不可路由、Worker 退出、死信、Docker 进程限制和 MongoDB 诊断补偿沿用阶段 4 的实际结果。学生端的 Redis 503 和 MongoDB 暂停保留阶段 5 浏览器证据。CNB rootless Docker 的宿主 cgroup 配额仍留待有相应能力的部署环境验证。阶段 7 的全员验收尚未执行。
