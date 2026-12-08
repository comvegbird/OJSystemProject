# W2 收尾验收报告

2026-12-06，实验工作树 `OJsystem-rcf_w2`，分支 `rcf_w2`，起点 `2d58c0a`。测试运行在 Docker Desktop Linux 29.10.1、cgroup v2 的 `ojw2reliabilityclose1206` Compose 项目。API 和 RabbitMQ 管理端只绑定回环，数据库、Redis、MongoDB 使用项目私有网络。已有阶段 4–6 判题、沙箱限制、恢复及 10/30/50/100 并发沿用历史证据。[原测试报告](test-report.md) · [已有可靠性实测](async-reliability-report.md) · [环境及构建日志](evidence/closeout-2026-12-06/setup.log)

## 多发布者接管与 Confirm 故障窗

三台隔离后端共享 MySQL 与 RabbitMQ。判题 Worker 暂停消费，测试探针从正常应用镜像派生，命中指定 Outbox 事件后只暂停发布者线程。数据库沿用原两分钟领取期限。

| 检查 | 实测结果 |
| --- | --- |
| 领取后、发布前退出 | A 领取事件 #483，提交 #242。MySQL 为 `SENDING`、无 `published_at`，Broker 无新增消息。 |
| Confirm 后、标记前退出 | B 对事件 #484、提交 #243 已收到真实 Confirm，且消息未被退回。代码到达 `markSent` 前置探针，Broker 新增 1 条 ready，数据库仍为 `SENDING`。 |
| 发布者同时在线时的隔离 | C 在 A、B 的两个锁仍有效时成功发布提交 #244。已领取记录的令牌未变化。 |
| 两发布者强停后的接管 | A、B 均以 137 退出。C 分别在真实租约过期后 1.764 s 和 2.947 s 领取 #483 和 #484，原 `event_id` 不变，最终为 `SENT`，标记字段清除。 |
| 重复物理投递与正式结果 | 开启消费者前有 4 条 ready 消息。恢复后 4 次发布与 4 次 ACK，#243 有一次预期重复投递，Worker 日志显示重复被忽略。三个提交各一次真实 AC，任务版本均为 2、执行重试为 0。学生 API、MySQL、Redis 及 MongoDB 判定一致，每个提交各有一个成功执行事件和一个诊断事件。队列排空，未发现遗留沙箱及新增悬空卷。 |

[故障驱动日志](evidence/closeout-2026-12-06/publishers.log) · [发布者 A](evidence/closeout-2026-12-06/publishers/publisher-a.log) · [发布者 B](evidence/closeout-2026-12-06/publishers/publisher-b.log) · [发布者 C](evidence/closeout-2026-12-06/publishers/publisher-c.log) · [Worker 幂等证据](evidence/closeout-2026-12-06/publishers/workers.log)

## 固定负载性能

1、2、4、8 Worker 各提交相同 60 条，有效吞吐分别为 0.545、0.896、1.402、1.823 条/秒。四档 240 条一致，无丢失或重试。主要等待在 RabbitMQ 排队，随扩容减少。8 Worker 时，Outbox 调度延迟和 Docker 容器生命周期是后续诊断重点。现有判题算法与安全限制沿用，生产路径只增加可选计时。[各阶段数据和方法](judge-performance-report.md)

## 稳态压力与资源回收

两个 Worker、固定题目及三个原始用例，计划每 2 秒发送一条、最多 450 条，约 15 分钟。使用 45 个重新生成的学生账号，每人 10 次提交，保持实际限流。准入上限为 450；出现 HTTP 错误、非 AC 终态、观测到待处理量超过 24、VM CPU 达到 85% 或内存达到 90% 连续三次采样、VM 数据盘达到 85%，或单轮超过 960 秒时停止新请求。测试记录储存服务的 CPU、内存和 PID 采样，以及每个判题容器、卷和资源清理事件。Redis 判题状态的 TTL 为 10 分钟，因此每分钟先拍摄终态缓存快照，收尾查询逐条核对正式结果、对应缓存版本与唯一 MongoDB 诊断。

实际首条至末条请求间隔 **900.337 秒**，MySQL 首条创建至末条结果为 **902.520 秒**。450 个 HTTP 成功响应、450 个唯一提交、450 个唯一任务、450 个诊断和 450 个 ACK 对应。两台 Worker 各执行 225 次，全部为 AC，任务版本均为 2，非预期重试为 0。最终直接查询时有 154 个 Redis 状态键已到 TTL，其终态和版本由过期前快照验证。吞吐 **0.499 条/秒**，平均端到端 **3.566 秒**，P95 **5.067 秒**。学生提交 HTTP 平均 36.150 ms，P95 49.437 ms。待处理提交峰值为 3，RabbitMQ `ready` 采样峰值为 0，未 ACK 峰值为 2，所有停止条件均未触发。[稳态指标](evidence/closeout-2026-12-06/soak/summary.json) · [数据复核](evidence/closeout-2026-12-06/evidence-check.json) · [过程日志](evidence/closeout-2026-12-06/soak.log)

426 个采样点显示 VM CPU 峰值 28.01%，内存峰值 2,937.8 MiB（37.77%），数据盘使用率为 1%。两台 Worker 在前后两分钟窗口的内存中位数均约 25 MiB，进程与线程总数保持在 3–4。后端在 60–180 秒和末两分钟窗口的内存中位数由 391.6 增至 473.9 MiB，后半程每两分钟的中位数约 468–474 MiB。其进程与线程数为 76–86，末次为 76。该观测支持本轮资源回收通过，后端 JVM 堆与非堆内存的长期走势仍需目标主机延长观测。[资源原始采样](evidence/closeout-2026-12-06/soak/2/450-samples.json)

稳态阶段按 ID 对上 **1,350 个判题容器与 1,350 个匿名卷**的销毁记录。拆除环境前，MySQL 共 702 条正式 AC、702 个执行事件和 702 个诊断事件，MongoDB 有 702 份诊断，故障提交 #243 只有一份。RabbitMQ 累计发布和 ACK 各 703 次，与 Confirm 窗口的一次预期重复吻合，主队列已清空。按项目和沙箱标签复查，容器、卷、网络、判题沙箱及悬空卷均为 0。Compose 对已经停止的两个测试发布者记录停止告警，末尾的删除和查询已验证。[清理及最终 SQL/Broker/MongoDB 输出](evidence/closeout-2026-12-06/cleanup.log) · [逐事件记录](evidence/closeout-2026-12-06/soak/2/450-docker-events.jsonl)

## 三端业务和缺陷回归

教师 API 发布作业 #2，Chrome 学生端实际提交 #241，观测 PENDING → RUNNING → AC 并查询历史。教师和管理员能读授权的正式结果及诊断，班外教师和其他学生返回 403。作业提交清单、教师工作区和管理员工作区仍缺。详细条目对照 W2 用户故事、CNB Issue 和 W1 迁移范围。[三端联调清单](business-integration.md)

| 缺陷 | 修复及回归 |
| --- | --- |
| 两题作业中只完成一题就被计为已完成 | 原镜像在一人仅部分完成时错误显示 50%，两人均至少有一题 AC 时错误显示 100%，移出一人后错误显示 200%。改为按当前班级成员，统计通过全部作业题的人数。新镜像的四个判题检查点分别为 0%、0%、50%、50%，移出完成者后为 0%，四条历史提交仍可计数。班外学生 403。[复现](evidence/closeout-2026-12-06/statistics-before.log) · [回归](evidence/closeout-2026-12-06/statistics-after.log) |
| 教师作业提交清单缺失 | 真实 `GET /api/assignments/2/submissions` 返回 404，统计和指定编号查询可用。按 #5 记录为 P0 交付缺项。[HTTP 日志](evidence/closeout-2026-12-06/business.log) |
| 文档列有题目编辑，Java 没有实现 | 修订契约为待实现，教师只使用已公开的创建、读取与知识点关联 API。[API 契约](api-contract.md) |
| W1 管理 API 未迁移到现有 Java 部署 | 管理员登录及跨班授权通过，用户管理和全站提交列表返回 404。[HTTP 日志](evidence/closeout-2026-12-06/business.log) |
| 历史沙箱挂载失败、清理竞态及依赖故障 | 原有 `/work` 匿名卷、同作用域回收、Docker 404 竞态、MySQL 503 修复沿用既有专项复测和 Maven 证据。[此前修复与回归](async-reliability-report.md) |

原生 Linux 目标主机部署复验和全员现场验收均待完成。远端 Issue #7 已更新并回读核对正文，维持 Open 状态。P0 业务、P1 扩展及后续迭代清单见联调报告。组员可按交接文档独立复现和核对修改，当前工作树的实验结果供正式分支的交付验收参考。[Issue #7 验收记录](acceptance-issue-7.md) · [CNB 回读记录](evidence/closeout-2026-12-06/issue-7-update.log) · [复现和代码交接](closeout-handoff.md) · [剩余任务及优先级](business-integration.md#待办及优先级)
