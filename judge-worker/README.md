# 判题 Worker（Java 21 / Spring Boot / Maven）

从 RabbitMQ 消费 `oj.judge.queue`，通过后端内部 API 领取任务，在 Docker
容器中编译/执行学生 Python、C、C++、Java 代码，再回报结果。Worker 本身是 Java 21 + Spring Boot 3.3.5，
学生代码运行在独立的多语言判题镜像 `oj-judge-runtime:1.0` 中。

## 技术栈

- Java 21 / Spring Boot 3.3.5 / Maven
- Spring AMQP：消息消费、手动 ACK、拒绝进入 DLQ
- Spring `RestClient`：调用 `/api/internal/judge/*`
- docker-java：创建和清理判题容器
- Jackson：消息、结果、诊断 JSON

## 构建与测试

```bash
cd judge-worker
./mvnw -s .mvn/settings.xml test
```

真实 Docker 专项测试（需要本机 Docker、`oj-judge-runtime:1.0` 镜像）：

```bash
RUN_DOCKER_IT=true ./mvnw -s .mvn/settings.xml test -Dtest=DockerExecutorIT
```

镜像构建：

```bash
docker build -t judge-worker:latest .
```

## 消息与租约协议

- 主队列：`oj.judge.exchange` → `oj.judge.queue`，路由键 `judge.execute`
- 死信：`oj.judge.dlx` → `oj.judge.dlq`
- 消息包含 `jobId` 与 `attempt`；Worker 调用 `POST /internal/judge/jobs/{id}/start`
  领取执行令牌，租约和失败重试由后端统一调度（最多 3 次，耗尽后置 `SYSTEM_ERROR`）
- 手动 ACK、Prefetch=1；重复/过期投递直接 ACK，不重复判题
- 心跳按租约间隔续约；发现租约丢失（409）后停止判题并丢弃结果
- 执行失败调用 `POST /internal/judge/jobs/{id}/retry`，由后端延迟重投
- 格式错误消息直接 NACK 进入 DLQ

## Docker 隔离

每个测试点创建独立容器：

- 无网络、只读根文件系统
- 非 root `65534:65534`
- `cap_drop=ALL`、`no-new-privileges`
- 1 CPU、32 进程、题目内存限制、swap 同限
- `/tmp` 16MiB noexec tmpfs；`/run/judge` 32MiB 可执行 tmpfs 用于编译产物
- Python/C/C++ 使用 `RLIMIT_AS` 限制内存；Java 使用 `-Xmx` + 容器内存上限并检测 OOM
- `/work` 匿名 volume，源码只读，编译命令固定不可注入
- 输出 64KiB 上限；容器内计时只统计学生程序执行时间（编译耗时单独记录，不计入学生用时）
- 执行后删除容器和匿名 volume；定时清理超过过期标签的遗留容器
- 不挂载 Docker Socket、宿主机目录、数据库密码或内部 token

## 结果

支持 `AC / WA / TLE / MLE / RE / CE / SYSTEM_ERROR`。MySQL 正式结果、Redis 缓存、
MongoDB 诊断由 Spring Boot 内部 API 统一落库；隐藏测试点不进入 `sampleResults`。
