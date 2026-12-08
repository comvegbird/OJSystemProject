# W2 收尾复现与代码交接

工作树为 `OJsystem-rcf_w2`，分支 `rcf_w2`，起点提交 `2d58c0a`。2026-12-06 的运行项目名为 `ojw2reliabilityclose1206`。其他成员可按下表查看自己负责的改动与证据，在各自正式交付分支复核。

## 代码改动

| 模块 | 修改与验证 |
| --- | --- |
| C/B 教学统计 | `TeachingMapper.countAcceptedStudents` 按当前班级成员及全部作业题目统计 AC，重复 AC 按题目去重。DTO 字段、返回结构与 `submissionCount` 的历史计数保留。两题故事在旧镜像复现，在新镜像验收 0/2 → 1/2、班外拒绝和移出成员后的 0/1。[原统计日志](evidence/closeout-2026-12-06/statistics-before.log) · [回归](evidence/closeout-2026-12-06/statistics-after.log) |
| E Worker 计时 | `JUDGE_PROFILE=1` 记录作业编号、尝试次数及 Docker、执行和内部 HTTP 分段，日志前缀为 `W2_JOB_TIMING`。语法编译时间是容器内 JSON 的内部观测字段，用户的 `timeUsedMs` 仍按运行时间计算。正常 Compose 默认关闭分段日志，卷、网络、UID/GID、CPU、内存、PID、seccomp 及文件系统参数沿用原值。[Worker](../../judge-worker/worker.py) · [沙箱入口](../../judge-worker/sandbox.py) |
| B/E/F 发布者测试 | `deploy/w2-closeout/Backend.Dockerfile` 从常规后端镜像构建测试派生镜像，只在该派生镜像编译 `OutboxProbe.java`。用指定事件 ID 暂停领取后或 Confirm 后的路径，再按 Compose 项目标记停止对应容器。使用实际两分钟数据库锁期限。[发布者测试](../../deploy/verify-w2-publishers.py) · [故障日志](evidence/closeout-2026-12-06/publishers.log) |
| D/A/F 业务验收 | `verify-w2-business.py` 复用阶段 5 Playwright 登录和提交，通过学生浏览器结合教师/管理员 API 走完整可用路径。`--statistics-story` 使用两道题、两名班内学生和一名外班学生验证完成率。[三端清单](business-integration.md) |
| F 压力采集 | `verify-w2-load.py` 保留原来的 10/30/50/100 并发入口，收尾脚本复用采样和数据核对。用各档专用账号识别数据，固定源代码字节。`verify-w2-closeout-load.py` 的 `scale` 逐级扩容，`soak` 以固定间隔发送并在超出测试边界时停止新请求。[扩容分段](judge-performance-report.md) |

现有未提交修复的回归证据仍保存在此前报告，包括 Docker Desktop 匿名卷挂载、Worker 清理竞态、空闲回收、MySQL 连接故障的 503 和 Maven 6 个常规用例。[异步可靠性报告](async-reliability-report.md)

## 跨模块联调契约

- 网页统一经 `/api` 和 Bearer JWT。提交成功返回真实 `id`、`createdAt` 和 `PENDING`。作业题目请求及提交带同一个 `assignmentId`。学生个人历史使用 `/me/submissions?assignmentId=...`。教师统计通过作业 `/statistics`，代码和诊断依赖提交编号与作业班级授权。[API 契约](api-contract.md)
- 学生端 `/ui/` 使用状态轮询，离开页面和到达终态时停止轮询。429 读取 `Retry-After`，503 时保留草稿和人工重试入口。服务端当前无 HTTP 提交幂等键，连接中断后先查个人记录。响应时间字段的后端口径为 UTC，现有 `LocalDateTime` JSON 可省略偏移量。[学生端说明](student-ui.md)
- MySQL 提交记录、判题任务、执行 Outbox 同事务提交。Redis 提供限流和状态缓存，详情仍查 MySQL 校验归属与正式状态，版本相同的缓存才可用于显示 `RUNNING` 进度。MongoDB 经诊断 Outbox 补偿，学生端只展示公开样例及允许公开的错误信息。诊断到达可能落后于正式结果。[Outbox 设计](outbox-design.md) · [MongoDB 结构](mongodb-schema.md)
- Broker 使用 `oj.judge.queue`，消息身份为 `(jobId, submissionId, attempt)`，Worker `/start` 取得执行令牌后才运行。RabbitMQ Confirm 未返回时可以发生重发，已 Confirm 但尚未标记 `SENT` 时同样可能发生重发。Worker 对未获令牌的重复交付 ACK，失效令牌的回报返回 409。开发、测试和部署的 Worker 服务令牌、沙箱标签及队列作用域须与所属环境匹配。[判题协议](judge-protocol.md)

## 真实运行命令

在实验工作树根目录使用 PowerShell。新复现需分配独立项目名，前缀为 `ojw2reliability`。Compose 只向回环暴露 API 28080 和 RabbitMQ 管理端口 25672，MySQL、Redis、MongoDB 无宿主端口。两个端口均须可用。浏览器实测使用本机 Chrome 与 Python Playwright。全程保持 Python 断言启用。

```powershell
$env:COMPOSE_PROJECT_NAME = 'ojw2reliabilityreproclose'
$env:COMPOSE_ENV_FILES = '.env.example'
$env:COMPOSE_FILE = 'docker-compose.yml;deploy/compose.w2-reliability.yml'
$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONUTF8 = '1'
$evidence = 'docs/W2/evidence/closeout-repro'
New-Item -ItemType Directory -Force $evidence | Out-Null

docker info --format 'server={{.ServerVersion}} cpus={{.NCPU}} memory_bytes={{.MemTotal}} cgroup={{.CgroupVersion}}'
docker compose --progress plain up -d --wait --wait-timeout 120 mysql redis mongodb rabbitmq
if ($LASTEXITCODE -ne 0) { throw 'Middleware startup failed' }
docker compose --progress plain build backend
if ($LASTEXITCODE -ne 0) { throw 'Backend build failed' }
docker build --progress plain -f deploy/w2-closeout/Backend.Dockerfile `
  --build-arg "BACKEND_IMAGE=$env:COMPOSE_PROJECT_NAME-backend:latest" `
  -t "$env:COMPOSE_PROJECT_NAME-probe:latest" .
if ($LASTEXITCODE -ne 0) { throw 'Probe build failed' }
$env:COMPOSE_FILE += ';deploy/w2-closeout/compose.yml'
docker compose --progress plain build judge-worker
if ($LASTEXITCODE -ne 0) { throw 'Worker build failed' }
docker compose up -d --no-build --wait --wait-timeout 100
if ($LASTEXITCODE -ne 0) { throw 'Isolated stack startup failed' }

python -u deploy/verify-w2-closeout-load.py scale --output "$evidence/scale" 2>&1 |
  Tee-Object "$evidence/scale.log"
if ($LASTEXITCODE -ne 0) { throw 'Scale check failed' }
python -u deploy/verify-w2-business.py --output "$evidence/business" 2>&1 |
  Tee-Object "$evidence/business.log"
if ($LASTEXITCODE -ne 0) { throw 'Business check failed' }
python -u deploy/verify-w2-publishers.py --output "$evidence/publishers" 2>&1 |
  Tee-Object "$evidence/publishers.log"
if ($LASTEXITCODE -ne 0) { throw 'Publisher check failed' }
python -u deploy/verify-w2-business.py --statistics-story --output "$evidence/statistics-after" 2>&1 |
  Tee-Object "$evidence/statistics-after.log"
if ($LASTEXITCODE -ne 0) { throw 'Statistics check failed' }
python -u deploy/verify-w2-closeout-load.py soak --workers 2 --output "$evidence/soak" 2>&1 |
  Tee-Object "$evidence/soak.log"
if ($LASTEXITCODE -ne 0) { throw 'Soak check failed' }

docker compose ps --all
docker ps -aq --filter "label=oj.judge.scope=$env:COMPOSE_PROJECT_NAME"
docker compose down --volumes --remove-orphans
docker ps -aq --filter "label=com.docker.compose.project=$env:COMPOSE_PROJECT_NAME"
docker volume ls -q --filter "label=com.docker.compose.project=$env:COMPOSE_PROJECT_NAME"
docker network ls -q --filter "label=com.docker.compose.project=$env:COMPOSE_PROJECT_NAME"
```

实际时间线先构建旧统计镜像，运行扩容、浏览器联调和故障接管，再对旧镜像运行 `--statistics-story` 保存失败输出。替换 Mapper 查询并重建后端与派生镜像后，在同一数据库上创建新测试作业复验，再运行稳态。以上命令可用当前已修复代码从空项目复现。回溯基线可用同一测试命令验证原 SQL `COUNT(DISTINCT user_id)`，数据库数据不需迁移。[首次镜像和启动日志](evidence/closeout-2026-12-06/setup.log) · [修复镜像重建](evidence/closeout-2026-12-06/statistics-build.log)
