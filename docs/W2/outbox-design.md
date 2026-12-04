# W2 Outbox 设计

`outbox_events` 与提交、判题任务在同一 MySQL 事务中写入。

| 字段 | 用途 |
|---|---|
| `id` | 事件 ID |
| `event_id` | 全局唯一事件 UUID |
| `event_type` | `CODE_JUDGE` |
| `aggregate_id` | submission/job ID |
| `payload` | 消息 JSON |
| `status` | `PENDING/SENT/FAILED` |
| `retry_count` | 重试次数 |
| `next_retry_at` | 下次重试时间 |
| `created_at` | 创建时间 |
| `published_at` | 确认发布时间 |

发布服务通过 Publisher Confirm 成功后标记 `SENT`；失败保留 `PENDING` 并有限重试。Outbox 不是 Worker 的正常轮询队列，RabbitMQ 负责任务分发。
