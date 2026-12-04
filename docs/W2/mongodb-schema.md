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

`submissionId` 建唯一索引。同一提交按该字段幂等写入。诊断包含各已执行测试点的状态和实测时间，学生接口只返回公开测试点。MongoDB 故障期间，MySQL Outbox 保留待写诊断。
