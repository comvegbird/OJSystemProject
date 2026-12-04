# W2 开发进度

更新于 2026-12-04。实验分支 `rcf_w2` 用于集成验证，基线为 `0b1e594`。

| 阶段 | 对应 Issue | 接手时的实现与验收状态 |
| --- | --- | --- |
| 0 定契约 | #6，兼顾 #5、#1、#3 | `f2d7b7d` 已提交目录及 API、RabbitMQ、Redis、MongoDB、Outbox 契约。 |
| 1 最小真实链路 | #5、#1、#3、#4、#2 | `f2d7b7d` 已接通 Compose、提交、Worker、前端轮询。README 记载 AC、WA 实测通过，仓库中尚无原始运行记录。 |
| 2 补全数据层 | #1 | `39ba950` 已提交教学表、Flyway V2、缓存原子更新、MongoDB upsert、Outbox 锁与重试。接手时未找到独立的真实中间件测试记录。 |
| 3 补全后端业务 | #5 | `0b1e594` 已提交课程、班级、作业、统计及权限逻辑。接手时未找到 W1 接口回归与教学业务测试记录。 |
| 4 加固判题 | #3 | 已实现并通过真实集成测试。覆盖完整状态、结果幂等、租约恢复、重试与死信、Docker 隔离和诊断补偿。 |
| 5 补全学生端 | #4 | 待做。已有阶段 1 的提交与轮询页面。 |
| 6 测试与部署收口 | #2 | 待做。已有 Compose 基线。 |
| 7 按清单验收 | #7 | 待做。按 P0 项逐条保留实测证据。 |

## 接手与遗留事项

- 当前工作树位于 `OJsystem-rcf_w2`，原目录仍处于 `main`，保有未跟踪的 `deploy/apply_api_alias.py`。
- 已核对 CNB Issue #1 至 #7 的分工、#3 判题 P0 细项及 #7 的判题验收条目，并与 CodeBuddy 会话内的八阶段计划和 `docs/W2` 契约对应。
- 阶段 4 修复了 Outbox 提前确认、租约到期无人恢复、重复回调冲突及 MongoDB 写失败无补偿的问题，补齐 CE、TLE、MLE 和进程级资源限制。
- 阶段 3 遗留核对项包括教师读取提交详情时的班级授权，以及提交历史的 `status`、`problemId` 筛选。原分支代码和 W2 API 契约在这两处存在差异。
- 本轮停在阶段 4。下次从阶段 5 学生端真实联调继续，阶段 6 补齐前序回归和部署记录，阶段 7 按 Issue #7 验收。

## 测试环境

- Windows 宿主机缺少可用的 Docker，WSL 启动返回 `REGDB_E_CLASSNOTREG`。验收转到 `rcf_w2` 的独立 CNB Linux 工作区，Compose 项目名为 `ojw2stage4`。
- 首轮云端实测中，AC、WA、TLE、RE、CE 通过。64 MiB 题目上的 256 MiB 分配实际成功，结果进入 WA。后续确认 CNB 使用无 cgroup 支持的 rootless Docker，已加入进程级资源限制。
- 修复后，AC、WA、TLE、RE、CE、MLE 全部实跑通过。逐条核对了 MySQL 正式结果、Redis 状态及其版本、MongoDB 诊断。学生版诊断仅显示公开测试点。
- 真实 RabbitMQ 重复投递和结果重复回报保持幂等。Worker 强制停止后任务续跑，过期令牌被拒绝。RabbitMQ 停机和不可路由时 Outbox 保留事件，恢复后补发。MongoDB 停机期间正式结果仍为 AC，恢复后补写诊断。第三次执行失败后正式状态为 `SYSTEM_ERROR`，死信队列收到对应消息。
- 最终 Worker 另行复验了容器内非 root 用户、CPU 亲和性、CPU 时间、地址空间、进程数、输出和临时目录上限。CNB 上确认了 Docker 参数与实际进程限制，宿主 cgroup 配额属于后续部署环境的验证项。
- 真实测试使用 MySQL 8.0.46、Redis 7.4.12、MongoDB 7.0.48、RabbitMQ 3.13.7 和 Docker 29.9.2-2。日志包含实际提交编号、状态、运行时间及故障恢复结果，见 [CNB 实测证据](evidence/stage4-cnb-2026-12-04.log)。复现入口见 [判题架构](judge-architecture.md)。
