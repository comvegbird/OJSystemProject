# W2 Redis Key 设计

| Key | 类型 | TTL | 用途 |
|---|---|---:|---|
| `oj:submission:{id}:status` | String(JSON) | 10 分钟 | 判题状态缓存 |
| `oj:rate:submission:{studentId}` | String | 60 秒 | 学生提交限流计数 |

状态 JSON 包含 `status`、`passedCases`、`totalCases`、`updatedAt`、`version`。写入必须带版本比较，旧状态不得覆盖终态。Redis 不是正式结果存储，MySQL 为准。
