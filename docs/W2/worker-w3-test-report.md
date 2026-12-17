# 判题 Worker 与公网验收记录

日期：2026-12-17  
分支：`rcf_w2`（交付仓库 `https://cnb.cool/Edward_Gaming/OJSystem.git`）  
部署入口：<http://119.29.83.70/> → `/ui/`

## 1. 自动化测试

- `judge-worker`：`mvn test` 编译通过；`RUN_DOCKER_IT=true mvn test -Dtest=DockerExecutorIT` → `Tests run: 4, Failures: 0, Errors: 0, Skipped: 0`。覆盖 AC/WA/TLE/RE/CE/MLE、1 秒时限计时、超大输出、非 root UID 65534、无网络和容器清理。
- `backend`：`mvn test` → `Tests run: 20, Failures: 0, Errors: 0, Skipped: 0`。

## 2. 公网判题链路

通过 `http://119.29.83.70/api/submissions` 提交 Problem 1（`A+B Problem`）：

| 提交 | 代码 | 结果 | timeUsedMs | 样例 |
| --- | --- | --- | --- | --- |
| 1 | `print(3)` | WA（隐藏点不一致） | 17 | case 1 passed |
| 2 | `print(0)` | WA | 17 | case 1 failed |
| 3 | 死循环 | TLE | 1001 | case 1 failed |
| 4 | `raise RuntimeError("boom")` | RE | 16 | case 1 failed |
| 5 | 语法错误 | CE | null | case 1 failed |
| 6 | 分配 200 MiB | MLE | 16 | case 1 failed |
| 7 | `a, b = map(int, input().split()); print(a + b)` | AC | 17 | case 1 passed |

## 3. 死信与重复/过期消息

停止 Worker 后创建提交 8（job 8），通过内部接口模拟 3 次领取/重试：

```text
attempt 0 start RUNNING -> retry -> PENDING retry_count=1
attempt 1 start RUNNING -> retry -> PENDING retry_count=2
attempt 2 start RUNNING -> retry -> SYSTEM_ERROR retry_count=3
judge_job.status = SYSTEM_ERROR, submission.status = SYSTEM_ERROR
error_message = Judge retry limit reached
```

重启 Worker 后，主队列里遗留的 3 条旧消息被消费并记录：

```text
Ignored duplicate or stale delivery for job=8 attempt=0
Ignored duplicate or stale delivery for job=8 attempt=1
Ignored duplicate or stale delivery for job=8 attempt=2
```

`oj.judge.queue` 深度归零，死信进入 `oj.judge.dlq`，提交保持 `SYSTEM_ERROR`，未重复执行学生代码。

## 4. 安全与入口

- `GET/POST http://119.29.83.70/api/internal/judge/jobs/...`（含携带真实 `X-Judge-Token`）均由云端 Nginx 返回 404。
- `/` 302 → `/ui/`，`/app/` 301 → `/ui/`；`/ui/`、`/ui/teacher/`、`/ui/admin/` 均返回 200。
- 生产 `.env` 使用随机 `JWT_SECRET`、`JUDGE_SERVICE_TOKEN` 及中间件独立凭据；admin / teacher1 默认口令已轮换，旧默认口令登录返回 401。
- 云端 Nginx 配置已更新并重载；备份为 `/etc/nginx/sites-available/ivat.pre-delivery-20261217`。
