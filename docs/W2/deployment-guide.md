# W2 部署与测试复现

原生 Linux 发布准备及 Docker Desktop 预检采用 [M8 部署手册](m8-linux-deployment.md)。下文用于开发与阶段测试复现。

使用 Linux Docker 或提供 Linux 容器的 Docker Desktop，以及 Docker Compose v2.24.4 或更高版本。后端以 Java 21 构建。宿主机直接运行 Maven 测试时同样使用 JDK 21。

## 开发环境

```bash
cp .env.example .env
docker compose up -d --build --wait
docker compose ps
curl -fsS http://127.0.0.1:8080/api/health/ready
```

学生端在 `http://127.0.0.1:8080/ui/`，RabbitMQ 管理界面在 `http://127.0.0.1:15672/`。开发种子账号见 [项目 README](../../README.md)。`/api/health` 展示各中间件状态；`/api/health/ready` 在依赖不可用时返回 HTTP 503。

| 配置 | 默认行为 |
| --- | --- |
| MySQL | 用独立应用账号访问指定数据库，MySQL 管理员账号用于初始化，数据保存在命名卷。 |
| Redis | 保留缓存和限流窗口的 TTL，关闭快照及 AOF。重启后状态由 MySQL 回填，限流开始新窗口。 |
| MongoDB | 诊断数据保存在命名卷；默认使用开发网络。配置 `OJ_MONGODB_URI` 可接入已有应用账号及认证数据库。 |
| RabbitMQ | 队列及消息数据保存在命名卷。管理账号由 `OJ_RABBITMQ_ADMIN_USER` 配置，应用账号由 `OJ_RABBITMQ_USER` 配置。 |
| Worker | 在同一 Docker 引擎中启动独立判题容器，学生代码容器只有每次判题自己的临时文件。 |

默认使用回环地址和开发凭据。长期测试环境可在初始化 RabbitMQ 后通过 `rabbitmqctl` 添加专用运行账号，在 `/` 虚拟主机仅授权 `oj.judge.*` 所需资源，给 Spring Boot 和 Worker 使用该账号，管理界面保留单独的管理员账号。更换已有数据卷的账号时，先在对应数据库或 Broker 中配置账号，再同步环境变量。Docker Socket 仅挂载到可信 Worker。

修改了前端或 Java 代码后运行 `docker compose up -d --build backend`。查看日志用 `docker compose logs -f backend judge-worker`，停止用 `docker compose down`。命名卷会保留，可以重新启动复测。

## 自动化测试

仅运行常规 JUnit 测试时，从 `backend/` 执行以下命令。

```bash
bash ./mvnw -s .mvn/settings.xml clean test
```

在 Windows PowerShell 中使用 `.\mvnw.cmd -s .mvn/settings.xml clean test`。从仓库根目录在 Linux Docker 主机执行完整验收。

```bash
bash deploy/verify-w2-stage6.sh
```

脚本为本次验证生成 `ojw2stage6-` 开头的独立项目名，清除该项目的宿主端口映射，并使用专用账号与数据库。Maven 的 `integration` profile 通过 Failsafe 从同一 Spring Boot 工程运行真实服务测试。Worker 与运行测试应用的容器位于同一网络。随后以打包后的后端启动，再重启验证此前结果与诊断持久化。

如果 Maven 已通过且隔离项目还在运行，可用相同的 `OJ_TEST_PROJECT` 和报告目录执行 `bash deploy/verify-w2-stage6.sh --deploy-only`，单独复验部署。

报告保存在 `backend/target/stage6/<项目名>/`，包括 Surefire、Failsafe、JaCoCo HTML/XML 以及重启核对数据。查看阶段 6 项目使用以下命令，替换为实际项目名。

```bash
COMPOSE_PROJECT_NAME=ojw2stage6-实际名称 docker compose --profile test \
  -f docker-compose.yml -f deploy/compose.stage6.yml logs tester backend judge-worker
```
