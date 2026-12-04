# W2 判题架构

提交事务写入 MySQL 的 `submission`、`judge_job` 和 `outbox_event`。发布任务在收到 RabbitMQ 确认且消息成功路由后将 Outbox 标为 `SENT`。Worker 手动确认消费，每个实例预取一条消息。任务由 MySQL 原子领取，默认租约 300 秒，执行中最多每 60 秒续约一次。

Worker 用固定版本的 Python 3.12 镜像逐个执行测试点。判题容器使用 `65534:65534`、禁用网络、丢弃全部 capabilities、启用 `no-new-privileges`。Docker 配置一个 CPU、题目内存上限、等量内存与 swap 总额、32 个进程。执行器也对学生进程施加单 CPU 亲和性、CPU 时间、地址空间和进程数限制。根文件系统只读，输入与源码写入每个容器独享的卷，临时目录限制为 16 MiB。标准输出和标准错误各限制 64 KiB，运行时按题目毫秒限制计时。Worker 正常结束时清理容器及数据卷，后续任务会清理同一 Compose 项目中过期的判题容器。

判题结束时正式结果和诊断补偿事件在同一个 MySQL 事务内持久化。Redis 在提交事务后写入带版本的状态，并通过 TTL 过期。诊断发布任务独立重试 MongoDB 写入，以 `submissionId` 幂等更新；学生响应只包含公开测试点信息。

## 故障恢复

| 场景 | 处理 |
| --- | --- |
| 消息重复投递 | 用 `jobId`、尝试编号和持有状态识别重复消息。相同令牌重复回报同一终态返回成功，保持第一次的结果。 |
| Worker 退出或环境异常 | 续约到期或 Worker 主动报告失败后，后台释放租约并通过 Outbox 重新投递。最多三次执行尝试，耗尽时写 `SYSTEM_ERROR` 并将失败事件送入 DLQ。 |
| RabbitMQ 不可用或无法路由 | Outbox 保留事件并逐步退避，单次退避最长 60 秒。恢复后重新发布。 |
| MongoDB 写入失败 | 诊断事件保留在 MySQL，MongoDB 恢复后重写诊断。 |

服务端口默认只绑定 Compose 宿主机的回环地址。课程判题环境用于隔离测试。

## 真实验收复现

在有 Linux Docker、Compose 和 Python 3 的专用验收环境中运行。脚本会暂停并恢复当前 Compose 项目中的判题 Worker、RabbitMQ 和 MongoDB，使用开发种子账号以及新增的测试提交。

```bash
export COMPOSE_PROJECT_NAME=ojw2stage4
export JUDGE_LEASE_SECONDS=12 JUDGE_RECOVERY_POLL_MS=1000
docker pull python:3.12.12-slim-bookworm
docker compose up -d --build --wait
python3 deploy/verify-w2-stage4.py
```
