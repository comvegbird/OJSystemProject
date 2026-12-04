# W2 MongoDB Schema

Collection：`judge_diagnostics`

```json
{
  "schemaVersion": "1.0",
  "submissionId": 1,
  "jobId": 1,
  "language": "python",
  "judgeResult": "WA",
  "testCases": [{"caseId": 1, "status": "AC", "executionTimeMs": 12}],
  "diagnostics": {"errorType": "output_mismatch", "publicErrorMessage": "程序输出不符合预期"},
  "createdAt": "2026-12-04T00:00:00Z"
}
```

`submission_id` 建唯一索引；同一提交重复写入必须幂等。MongoDB 故障不得改变 MySQL 正式结果。
