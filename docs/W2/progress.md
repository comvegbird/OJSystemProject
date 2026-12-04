# W2 开发进度

更新于 2026-12-05。实验分支 `rcf_w2` 用于集成验证，接手基线为 `0b1e594`。

| 阶段 | 对应 Issue | 实现与验收状态 |
| --- | --- | --- |
| 0 定契约 | #6，兼顾 #5、#1、#3 | `f2d7b7d` 已提交目录及 API、RabbitMQ、Redis、MongoDB、Outbox 契约。 |
| 1 最小真实链路 | #5、#1、#3、#4、#2 | `f2d7b7d` 已接通 Compose、提交、Worker、前端轮询。README 记载 AC、WA 实测通过，仓库中尚无原始运行记录。 |
| 2 补全数据层 | #1 | `39ba950` 已提交教学表、Flyway V2、缓存原子更新、MongoDB upsert、Outbox 锁与重试。接手时未找到独立的真实中间件测试记录。 |
| 3 补全后端业务 | #5 | `0b1e594` 已提交课程、班级、作业、统计及权限逻辑。接手时未找到 W1 接口回归与教学业务测试记录。 |
| 4 加固判题 | #3 | 已实现并通过真实集成测试。覆盖完整状态、结果幂等、租约恢复、重试与死信、Docker 隔离和诊断补偿。 |
| 5 补全学生端 | #4 | P0 已实现并通过真实 Chromium 联调。包括课程、作业、题库、提交记录、判题诊断、限流和草稿。优秀题解、AI 入口属于 P1。 |
| 6 测试与部署收口 | #2 | 已完成 Maven 回归、真实中间件集成、覆盖率和 Compose 部署冒烟。 |
| 7 按清单验收 | #7 | 待做。按 P0 项逐条保留实测证据。 |

## 接手与遗留事项

- 当前工作树位于 `OJsystem-rcf_w2`，原目录仍处于 `main`，保有未跟踪的 `deploy/apply_api_alias.py`。
- 已核对 CNB Issue #1 至 #7 的分工、#3 判题 P0 细项及 #7 的判题验收条目，并与 CodeBuddy 会话内的八阶段计划和 `docs/W2` 契约对应。
- 阶段 4 修复了 Outbox 提前确认、租约到期无人恢复、重复回调冲突及 MongoDB 写失败无补偿的问题，补齐 CE、TLE、MLE 和进程级资源限制。
- 阶段 3 的提交历史筛选已在阶段 5 补齐。阶段 6 补齐教师按作业班级查询提交与诊断的权限、知识点关联及相应回归测试。
- 本轮停在阶段 6。下一轮从阶段 7 开始，按 Issue #7 逐项验收。

## 测试环境

- Windows 宿主机缺少可用的 Docker，WSL 启动返回 `REGDB_E_CLASSNOTREG`。验收转到 `rcf_w2` 的独立 CNB Linux 工作区，Compose 项目名为 `ojw2stage4`。
- 首轮云端实测中，AC、WA、TLE、RE、CE 通过。64 MiB 题目上的 256 MiB 分配实际成功，结果进入 WA。后续确认 CNB 使用无 cgroup 支持的 rootless Docker，已加入进程级资源限制。
- 修复后，AC、WA、TLE、RE、CE、MLE 全部实跑通过。逐条核对了 MySQL 正式结果、Redis 状态及其版本、MongoDB 诊断。学生版诊断仅显示公开测试点。
- 真实 RabbitMQ 重复投递和结果重复回报保持幂等。Worker 强制停止后任务续跑，过期令牌被拒绝。RabbitMQ 停机和不可路由时 Outbox 保留事件，恢复后补发。MongoDB 停机期间正式结果仍为 AC，恢复后补写诊断。第三次执行失败后正式状态为 `SYSTEM_ERROR`，死信队列收到对应消息。
- 最终 Worker 另行复验了容器内非 root 用户、CPU 亲和性、CPU 时间、地址空间、进程数、输出和临时目录上限。CNB 上确认了 Docker 参数与实际进程限制，宿主 cgroup 配额属于后续部署环境的验证项。
- 真实测试使用 MySQL 8.0.46、Redis 7.4.12、MongoDB 7.0.48、RabbitMQ 3.13.7 和 Docker 29.9.2-2。日志包含实际提交编号、状态、运行时间及故障恢复结果，见 [CNB 实测证据](evidence/stage4-cnb-2026-12-04.log)。复现入口见 [判题架构](judge-architecture.md)。

## 阶段 5 浏览器验收

- 2026-12-05 在独立 CNB Compose 项目 `ojw2stage5` 中用 Chromium 156.0.8078.4 联调。课程、班级、知识点筛题、私有作业权限、草稿不可见和截止限制均通过。
- 作业提交 #1 实测 **PENDING → RUNNING → AC**，离开页面停止查询，返回并刷新能继续查询，终态后不再轮询。作业进度由 0 / 1 更新为 1 / 1，诊断只展示公开样例。自主练习 #2 实测 WA，历史筛选和刷新恢复通过。390px 宽度与登录过期处理通过。
- Redis 实测 HTTP 429，`Retry-After` 为 59 秒。Redis 停机时实测 HTTP 503，两次都验证了草稿在刷新后恢复。首次切换到 MongoDB 场景时 Redis 刚启动，提交仍收到 503。等待 Redis 健康后仅复验 MongoDB 停机，确认提交 #3 显示正式 AC 与诊断暂缺提示。最终四个中间件健康检查均为 UP。
- CNB 的 Docker 目录挂载未向后端提供前端文件，已改为在 Compose 镜像内打包静态文件。登录恢复同时兼容契约的 `/api/me` 和原有 `/api/auth/me`。
- [实测日志](evidence/stage5-chromium-2026-12-05.log) · [课程截图](evidence/stage5-courses.png) · [作业截图](evidence/stage5-assignment.png) · [判题截图](evidence/stage5-judgment.png) · [限流截图](evidence/stage5-rate-limit.png) · [学生端说明与复现](student-ui.md)

## 阶段 6 测试与部署

- 2026-12-05 在 CNB 独立项目 `ojw2stage6-real` 实测。Surefire 6 项、Failsafe 5 项全部通过，共 11 项，失败、错误和跳过均为 0。JaCoCo 行覆盖率 87.4%（774 / 886）。
- 本轮覆盖 W1 核心回归、作业 WA → AC → WA、班级授权、Flyway V1 → V3 升级、MySQL 三表事务回滚、真实 Redis TTL 与并发限流、RabbitMQ Confirm 和消费 ACK、MongoDB 诊断与唯一索引。
- 打包后端重启后，作业 #2 的正式结果、诊断和统计保持。两个 Docker Worker 同时运行提交 #7、#8，两条均得到 AC。Redis 停机时就绪检查返回 503，正式 AC 仍从 MySQL 返回；Redis 恢复后的精确键查询读到回填状态和 TTL。
- Compose 固定了中间件及运行基础镜像的版本，添加了环境变量示例和独立测试覆盖文件。阶段 4、5 的故障、资源限制及浏览器证据沿用原始记录。CNB 的宿主 cgroup 配额仍待其他部署环境验证。
- [部署与一键复现](deployment-guide.md) · [测试计划](test-plan.md) · [用例](test-cases.md) · [测试报告](test-report.md) · [实测日志](evidence/stage6-cnb-2026-12-05.log)
