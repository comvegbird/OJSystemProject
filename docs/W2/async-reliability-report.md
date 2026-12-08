# W2 异步判题可靠性与并发实测

2026-12-06（UTC+8），实验分支 `rcf_w2`，基线提交 `2d58c0a`。本机使用 Docker Desktop Linux 引擎 29.10.1 和 WSL 2，启用 cgroup v2。Docker VM 可见 32 个逻辑 CPU、约 7.60 GiB 内存。测试使用独立 Compose 项目 `ojw2reliability1206`、自有 MySQL/MongoDB/RabbitMQ 卷和两个 Worker。已有阶段 4、5、6 及本机六种判题结果沿用其原始证据。

## 1. 既有证据审查

| 范围 | 脚本实际检查 | 证据边界 |
| --- | --- | --- |
| 本机六种判定 | `verify-w2-stage4.py` 真实提交 Python，核对学生提交详情、`judge_job`、Redis 状态和版本、诊断 API。AC 额外直查 MongoDB，报告有 3 个测试点、2 个隐藏点。首轮 Worker 日志的 10 条作业编号和终态逐条对得上，六类判定对应的任务均为版本 2、重试 0、唯一执行事件 SENT。 | 其余五类的诊断来自 API，首轮只有 AC 的 MongoDB 原始文档查询。详情中的正式状态来自 MySQL。已有脚本逐条核对的是 `judge_job`，正式 `submission` SQL 和 RabbitMQ 计数由本轮补查。 |
| 已测资源边界 | 探针分别验证了 RLIMIT、cgroup CPU 节流、cgroup OOM、PID 封顶、墙钟超时、输出和 tmpfs 上限。事件复测按 ID 对上 14 个沙箱及工作卷的创建和销毁。 | 已有清理日志覆盖正常退出及探针触发的 OOM。运行中强杀 Worker 后的闲置资源回收另测。 |
| 阶段 4、6 的消息和持久化 | Outbox 确认、断线和路由丢失后补发、有限重试和死信、终态后重复消息、旧令牌拒绝、Worker 租约恢复、MongoDB 诊断补偿、双 Worker 并行和 MySQL 事务回滚均有真实服务证据。 | RabbitMQ 停机后提交主要验证 Outbox 新事件补发。已确认且待消费的消息、已投递未 ACK 的消息跨 RabbitMQ 重启，以及 MySQL 启停时的重投，需要独立断言。 |

[本机判题日志](evidence/desktop-judge-e2e-2026-12-06.log) · [沙箱日志](evidence/desktop-judge-sandbox-2026-12-06.log) · [阶段 4 日志](evidence/stage4-cnb-2026-12-04.log) · [阶段 6 日志](evidence/stage6-cnb-2026-12-05.log) · [真实中间件 Maven 测试](../../backend/src/test/java/com/oj/integration/RealStackIT.java)

### Worker 的 `/work` 匿名卷

`Mount('/work', None, type='volume')` 将挂载提交为 Docker Engine 的结构化 volume Mount，由 Engine 分配匿名卷。Docker Desktop 首次创建容器时拒绝了旧参数生成的 `/work` 挂载字符串。代码继续在启动容器前使用 Docker API 把源代码和用例输入写入该独立卷，沙箱内文件为 `0444`，进程以 UID/GID 65534 运行，容器删除时带 `v=True`。挂载仍由 Docker 管理，业务侧的 API、队列和存储契约沿用原实现。当前 Docker Desktop Linux 引擎支持该配置。Docker Engine 文档记录了匿名卷省略源和删除容器时清理匿名卷的行为，因此预计兼容支持结构化 Mount 的 Linux Engine。CNB 原生 Linux 的历史运行使用旧挂载写法。改动后的目标服务器、rootless 和旧版 Engine 仍需部署实测。[本机挂载和清理证据](docker-desktop-judge-report.md) · [Docker Volumes](https://docs.docker.com/engine/storage/volumes/) · [Docker Engine API](https://docs.docker.com/reference/api/engine/version/v1.47/)

## 2. 异步可靠性

| 场景 | 实测结果 |
| --- | --- |
| 正常投递、运行中和终态后的重复消息 | 通过。提交 #1 运行中额外投递一份，第一条 ACK 到达时原任务仍为 RUNNING、版本 1。原任务完成后累计新增 2 条 ACK。终态再投递和相同结果回报不改变版本及正式结果，冲突回报返回 409，诊断 Outbox 只有一条。 |
| Broker 停机与不可路由 | 通过。提交 #2、#3 的执行 Outbox 保持 PENDING，重试计数为 1，恢复后 SENT，两条均为 AC。 |
| Broker 重启时已有 ready 消息 | 通过。提交 #11 的执行 Outbox 已 SENT、消费端为 0，重启前后均有 1 条 ready 消息。恢复消费者后版本 2、重试 0、AC。 |
| Broker 重启时已有未 ACK 消息 | 通过。提交 #12 重启前有 1 条未确认消息。重启后、Worker 解冻前，原编号、attempt 0、持久化模式 2 的消息仍可读到。Worker 恢复后任务进入正式 AC。 |
| MongoDB 停机及补偿 | 通过。提交 #9 保留 MySQL/Redis AC，诊断 Outbox 重试后补写成功，判题任务版本不变。 |
| Redis 停机、恢复与回填 | 通过。Redis 停机时已入队的 #19 完成 AC，任务为版本 2、重试 0。新提交返回 503，数据库按唯一标记查询为 0 行。Redis 恢复后查询详情回填 AC，版本与 MySQL 一致。 |
| MySQL 停机，Worker 尚未领取 | 通过，已修复新提交响应。已入队的 #20 在停机时出现真实重投，ACK 未增长。新提交在 5,125 ms 收到 503，恢复后按唯一标记查询为 0 行。#20 恢复后为 AC、版本 2、判题重试 0。 |
| MySQL 停机，Worker 已在执行 | 通过。#21 正式结果回报得到 503，停机前后的 ACK 保持 14。MySQL 恢复后，原消息重投被识别为旧交付，任务租约恢复，同一提交最终 AC、版本 4、判题重试 1，两个执行 Outbox 均为 SENT，诊断只有一个。 |
| Worker 强停和过期沙箱清理 | 通过，已修复。基线提交 #10 租约恢复为 AC、版本 4、重试 1，旧令牌回报返回 409。旧沙箱退出后，容器和匿名卷在回收标签过期 40 秒后仍存在。Worker 现每 30 秒扫描同作用域的到期沙箱。复测提交 #18 同样恢复为 AC、版本 4、重试 1，队列闲置时在到期后约 28 秒查询确认旧容器和匿名卷均已删除。 |
| 三次执行失败和死信 | 通过。隔离环境临时让 Worker 使用无 Python 运行时的 Redis 镜像。提交 #17 实际失败 3 次，MySQL 和学生 API 返回 SYSTEM_ERROR，RabbitMQ 死信包含同一任务编号，随后恢复正常 Worker 镜像。 |

首轮 Broker 重启用例把管理接口的暂时断连当成失败。首轮 Redis/MySQL 用例调用的 `docker compose start judge-worker` 会启动依赖服务，导致故障注入提前解除。复测对管理接口等待重连，依赖故障期间按隔离项目的容器 ID 启动两台 Worker。Redis 后续改用每次唯一的请求标记，避免把前次脚本误接收的提交计入本轮。MySQL 执行中故障判定收紧为实际结果回报失败。各轮原始证据保留。

基线 MySQL 停机时，客户端提交等待 12 秒超时，服务端在数据库恢复后仍落库为 #15 并判为 AC。修复将 Hikari 默认连接获取等待限定为 5 秒，并通过统一错误包封返回 HTTP 503，覆盖 JWT 用户查询期间发生的连接异常。

修复后在 Java 21 镜像运行 Maven Surefire，6 项通过。离线首轮因缓存缺少测试依赖而中止，联通仓库配置的 Maven 镜像源后复跑成功。[Maven 原始输出](evidence/reliability-2026-12-06/maven-test.log)

最终 Worker 镜像再次通过运行中重复交付、三次失败后的死信和强停恢复。提交 #314 恢复为 AC、版本 4、重试 1。沙箱清理标签过期约 28 秒后，队列闲置时确认该容器和其匿名卷均已删除。[最终 Worker 复测](evidence/reliability-2026-12-06/worker-final-retest.log)

[首轮日志](evidence/reliability-2026-12-06/faults.log) · [过期容器与卷查询](evidence/reliability-2026-12-06/idle-baseline-inspect.log) · [超时后落库 SQL](evidence/reliability-2026-12-06/mysql-late-submission.log) · [故障复测日志](evidence/reliability-2026-12-06/faults-retest.log) · [数据库与 Redis 复测](evidence/reliability-2026-12-06/dependency-retest.log)

## 3. 并发与稳定性

两台 Worker 每台只预取并处理一条消息。各档请求使用同一个公开 A+B 题目，每条提交实际执行 3 个测试点。每档只有一批并发请求。测试客户端通过屏障放行请求，用请求起止时间核对实际重叠数。压测后逐条核对学生 API、MySQL 的提交和任务、Outbox 消息标识及发布状态、Redis 缓存版本、MongoDB 诊断、Worker 完成日志、RabbitMQ ACK 和 Docker 事件。

首轮 10 档在判题落库后中止。采集脚本把 MongoDB BSON Long 序列化后得到的对象用作 Python 字典键，触发类型错误。修正为按十进制字符串传输 ID 后，重新从 10 档开始。首轮日志和原始数据单独保存。[首轮负载日志](evidence/reliability-2026-12-06/load.log)

随后 50 档触发升级拦截。50 条最终全部 AC，但提交 #80 的首次尝试收到 404，Outbox 创建 attempt 1 后恢复，累计 ACK 为 51，判题任务版本 4。本轮 Worker 堆栈同时记录了另一台 Worker 删除容器时，Docker SDK 在列表查询后补做 inspect 收到 404。清理现直接从 Docker 列表响应取标签，并区分 Docker 异常和后端 HTTP 异常。首轮 50 档的 2% 指出现了 1 条非预期重试，50 条正式结果均已落库。[50 档 Worker 日志](evidence/reliability-2026-12-06/load-retest/50-workers.log) · [#80 的 Outbox 原始行](evidence/reliability-2026-12-06/load50-investigation.log)

吞吐的分母是该档 MySQL 中最早提交创建到最晚判题完成的时间。端到端耗时用每条提交的 `finished_at - created_at`，含排队时间。Worker 阶段耗时用 `finished_at - started_at`。P95 使用最近秩法。失败率采用严格验收口径，包含请求失败、遗漏、错误判定、非预期重试和结果不一致。队列和资源为采样峰值，RabbitMQ 管理端更新有延迟。CPU 和内存指标取 Docker Linux VM 的 `/proc/stat` 与 `/proc/meminfo`。每服务 CPU 和内存原始采样保存在负载目录。

| 并发 | 一致的 AC | 吞吐（条/秒） | 平均端到端（秒） | P95 端到端（秒） | Worker 平均（秒） | 失败率 | RabbitMQ ready 峰值 | VM CPU 峰值 | VM 内存峰值 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 10/10 | 0.675 | 10.433 | 14.795 | 2.218 | 0% | 4 | 16.66% | 2,740.9 MiB（35.23%） |
| 30 | 30/30 | 0.826 | 20.049 | 36.226 | 2.320 | 0% | 24 | 29.04% | 2,771.4 MiB（35.63%） |
| 50 | 50/50 | 0.837 | 32.623 | 57.374 | 2.250 | 0% | 40 | 26.18% | 2,916.4 MiB（37.49%） |
| 100 | 100/100 | 0.912 | 57.544 | 105.229 | 2.139 | 0% | 82 | 29.63% | 2,967.3 MiB（38.14%） |

最终四档各观测到 2 条同时 RUNNING，未确认消息峰值均为 2。两个 Worker 各完成 95 条。190 条 HTTP 请求和提交 ID 一一对应，任务均为版本 2、重试 0，RabbitMQ 累计新增 190 个 ACK。每条都有一个已发送的执行 Outbox 和一个已发送的诊断 Outbox，学生 API、MySQL、Redis 和 MongoDB 的结果一致。570 个判题容器与 570 个匿名卷均按 ID 对上生命周期事件，每档结束时无遗留判题容器或新增悬空卷。整个复测未触发升级停止条件。[指标 JSON](evidence/reliability-2026-12-06/load-final/summary.json) · [最终压测日志](evidence/reliability-2026-12-06/load-final.log) · [逐条证据复核](evidence/reliability-2026-12-06/load-evidence-check.log)

100 档的 Worker 平均执行阶段耗时约 2.14 秒，最晚结果在最早提交后 109.629 秒落库。至少采样到 82 条 ready 消息和 98 条 PENDING 提交，新增等待主要出现在排队阶段。本轮验收按数据一致性和资源边界判定，Issue 未给出端到端延迟阈值。

测试结束时 RabbitMQ 主判题队列的 ready 和未 ACK 均为 0。关闭隔离 Compose 项目并删除其测试卷后，按项目与 Worker 沙箱标签查询，容器、项目卷、网络及判题沙箱计数均为 0。[清理命令和原始输出](evidence/reliability-2026-12-06/cleanup.log)

## 4. 验收边界

- 已有阶段 4、5、6 证据继续适用于教学链路、Maven 回归、MongoDB 补偿、Redis 原子限流和 MySQL 事务回滚。本轮保留这些用例的来源及各运行环境。
- Issue #5 的详情接口当前先查询 MySQL 完成归属检查，正式状态也取自 MySQL。Redis 在详情接口提供匹配版本的运行进度，并在缓存缺失时回填。若以命中缓存后省去 MySQL 读取作为验收条件，这条仍未完成。[当前实现](../../backend/src/main/java/com/oj/service/SubmissionService.java)
- 按本轮的单节点和双 Worker 拓扑判断判题可靠性。多发布者和 Confirm 成功后进程退出已在收尾阶段补测。稳态压力、扩容实验和跨模块结论统一记录在收尾报告。HTTP 响应丢失后的客户端重发、RabbitMQ 节点或磁盘永久丢失、原生 Linux 服务器重验匿名卷仍待独立验证。[收尾报告](closeout-report.md)
- 优秀题解、学生多份题解展示、AI 错题分析数据准备和全员现场验收沿用 Issue 的待验收状态。历史生产业务数据库迁移仍需在专用副本上验证，已有 Maven 证据是创建测试数据后进行 Flyway 升级及事务回滚。

[Issue #7 验收清单](acceptance-issue-7.md) · [Issue #2 测试部署](https://cnb.cool/2024150007/OJsystem/-/issues/2) · [Issue #3 判题](https://cnb.cool/2024150007/OJsystem/-/issues/3) · [Issue #7 原文](https://cnb.cool/2024150007/OJsystem/-/issues/7)

## 复现

在仓库根目录的 PowerShell 运行。项目名使用以 `ojw2reliability` 开头的全新名称。两个测试端口分别是回环地址上的 28080（HTTP API）和 25672（RabbitMQ 管理）。MySQL、Redis 和 MongoDB 无宿主机端口。测试使用 `.env.example` 的测试默认凭据，租约为 30 秒、恢复轮询为 1 秒。每轮负载用新种子账号，每账号最多发 10 次，保持默认 Redis 限流有效。

```powershell
$env:COMPOSE_PROJECT_NAME = 'ojw2reliabilityrepro'
$env:COMPOSE_FILE = 'docker-compose.yml;deploy/compose.w2-reliability.yml'
$env:COMPOSE_ENV_FILES = '.env.example'
$env:JUDGE_LEASE_SECONDS = '30'
$env:JUDGE_RECOVERY_POLL_MS = '1000'
$env:PYTHONIOENCODING = 'utf-8'
$evidence = 'docs/W2/evidence/reliability-repro'
New-Item -ItemType Directory -Force $evidence | Out-Null

docker image inspect python:3.12.12-slim-bookworm
if ($LASTEXITCODE -ne 0) { docker pull python:3.12.12-slim-bookworm }
docker compose --progress plain up -d --build --wait --wait-timeout 180 2>&1 |
    Tee-Object "$evidence/setup.log"
if ($LASTEXITCODE -ne 0) { throw 'Compose setup failed' }
python -u deploy/verify-w2-reliability.py duplicate outbox-outage outbox-route broker-ready broker-inflight redis mysql mysql-inflight mongo dead-letter worker-exit 2>&1 |
    Tee-Object "$evidence/faults.log"
if ($LASTEXITCODE -ne 0) { throw 'Fault check failed. Review faults.log before the load test.' }
docker compose logs --no-color backend judge-worker rabbitmq mysql redis mongodb > "$evidence/faults-services.log"
python -u deploy/verify-w2-load.py --output "$evidence/load" 2>&1 | Tee-Object "$evidence/load.log"
if ($LASTEXITCODE -ne 0) { throw 'Load check failed. Review load.log and inspect the isolated project.' }
docker compose ps --all
docker ps -aq --filter "label=oj.judge.scope=$env:COMPOSE_PROJECT_NAME"
docker compose down --volumes
docker ps -aq --filter "label=com.docker.compose.project=$env:COMPOSE_PROJECT_NAME"
docker volume ls -q --filter "label=com.docker.compose.project=$env:COMPOSE_PROJECT_NAME"
docker network ls -q --filter "label=com.docker.compose.project=$env:COMPOSE_PROJECT_NAME"
```

负载脚本每档同时放行全部客户端，只在上一档的请求、数据一致性、ACK 和资源回收检查通过后升级。单档耗时达到 180 秒、已观测队列总量超过 100、CPU 达到 85% 或内存达到 90% 连续三次采样时停止升级。已接收的任务由隔离环境继续收尾。负载数据保存 HTTP 请求及耗时、MySQL 记录、Redis/MongoDB、队列和 Docker VM 样本、Worker 原始日志、沙箱及卷事件。
