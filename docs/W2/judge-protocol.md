# W2 Worker 判题协议

内部接口均使用 `X-Judge-Token`。后端和 Worker 必须配置相同的至少 32 字符私有随机 `JUDGE_SERVICE_TOKEN`，已公开的旧开发默认令牌不再允许使用；缺失或错误令牌返回 403。Worker 从 RabbitMQ 获取 `jobId` 和从 0 开始的 `attempt`，旧消息省略 `attempt` 时按 0 处理。

| 方法和路径 | 行为 |
| --- | --- |
| `POST /api/internal/judge/jobs/{id}/start` | 发送 `{ "attempt": 0 }`。成功领取返回 `executionToken` 和 `leaseSeconds`。当前任务已在执行、已完成或尝试编号已过期时，返回现有状态且省略令牌。 |
| `GET /api/internal/judge/jobs/{id}` | 返回源代码、资源限制和测试点供受信 Worker 执行。 |
| `POST /api/internal/judge/jobs/{id}/heartbeat` | 使用 `executionToken` 续约，可同时上报公开样例的 `passedCases` 和 `totalCases`。 |
| `POST /api/internal/judge/jobs/{id}/result` | 使用 `executionToken` 回报终态和实测值。与首次回报令牌及终态相同的请求收到 `duplicate: true`。 |
| `POST /api/internal/judge/jobs/{id}/retry` | 使用 `executionToken` 报告执行环境或传输故障，由 MySQL 事务记录重试或系统失败。 |

过期执行令牌、终态冲突和超时租约返回 HTTP 409。`AC`、`WA`、`CE`、`RE`、`TLE`、`MLE` 属于正常判题终态。`SYSTEM_ERROR` 表示系统故障，诊断可暂缺执行时间和内存。
