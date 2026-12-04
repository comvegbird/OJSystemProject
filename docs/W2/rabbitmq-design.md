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
  "taskType": "CODE_JUDGE"
}
```

要求：Publisher Confirm、手动 ACK、Prefetch=1、有限重试、死信隔离。WA/TLE/RE 是正常评测结果，不作为消息异常重试。
