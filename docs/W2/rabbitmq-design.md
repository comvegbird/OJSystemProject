# W2 RabbitMQ 契约

- Exchange：`oj.judge.exchange`（Direct，持久化）
- Queue：`oj.judge.queue`（持久化）
- Routing Key：`judge.execute`
- DLX：`oj.judge.dlx`
- DLQ：`oj.judge.dlq`
- DLQ Routing Key：`judge.failed`

消息体：

```json
{
  "schemaVersion": "1.0",
  "eventId": "judge-event-1",
  "jobId": 1,
  "submissionId": 1,
  "taskType": "CODE_JUDGE",
  "attempt": 0
}
```

要求：Publisher Confirm、手动 ACK、Prefetch=1、有限重试、死信隔离。WA/TLE/RE 是正常评测结果，不作为消息异常重试。

`attempt` 为从 0 开始的执行尝试编号。任务耗尽三次尝试后，`JUDGE_FAILED` 事件携带已用尝试次数，投递至 `oj.judge.dlx`。消息使用持久化模式，生产者同时核对确认和不可路由返回。
