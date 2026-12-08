# OJ 原生 Linux 部署准备

准备一台专用 Linux Docker 主机、Compose v2.24.4 或更高、固定版本镜像的仓库访问和同机 TLS 反向代理。本轮在 Docker Desktop 的 Linux 容器中验证配置。原生 Linux 内核、cgroup、seccomp、代理与网络策略仍需现场复验。 [Compose 覆盖文件](../../deploy/compose.linux.yml) · [环境样例](../../deploy/linux.env.example)

## 初始化及启动

1. 将环境样例复制到私有目录，权限设为 0600。独立生成 MySQL 管理员和应用密码、Redis 密码、MongoDB 管理员和应用密码、RabbitMQ 管理员和应用密码、JWT 签名及 Worker 令牌。MongoDB 应用密码可用 `openssl rand -hex 32` 生成，便于直接用于 URI。站点来源填实际协议、主机和非默认端口，无尾斜杠。模型初始关闭。启用前核对代码出站范围、密钥和调用预算。
2. 先启动中间件。空卷上 MySQL 建库和应用账号，MongoDB 初始化脚本建立目标库的 readWrite 应用账号。RabbitMQ 首次仅建立管理员，按下方命令创建单独运行账号。后端首次启动时 Flyway 依次执行 V1–V6。已有卷换凭据时先在对应服务中修改并验证，再同步环境变量。 [数据库迁移](database-design.md)
3. 从本机回环入口创建新的强密码管理员并转让系统管理员权限。新会话确认后停用四个开发账号 admin、teacher1、student1、student2。核对示范题和课程的处置、TLS 与授权后开放代理。W1 历史库迁移使用隔离副本。

```bash
set -euo pipefail
umask 077
OJ_ENV=/secure/oj/oj.env
oj() { docker compose --env-file "$OJ_ENV" -f docker-compose.yml -f deploy/compose.linux.yml "$@"; }
oj config --quiet
oj up -d --wait mysql redis mongodb rabbitmq
read -r -p 'RabbitMQ 应用账号：' OJ_BOOT_USER
read -r -s -p 'RabbitMQ 应用密码：' OJ_BOOT_PASSWORD
printf '\n'
export OJ_BOOT_USER OJ_BOOT_PASSWORD
oj exec -T -e OJ_BOOT_USER -e OJ_BOOT_PASSWORD rabbitmq sh -ec \
  'rabbitmqctl add_user "$OJ_BOOT_USER" "$OJ_BOOT_PASSWORD" >/dev/null &&
   rabbitmqctl set_permissions -p / "$OJ_BOOT_USER" "^oj\\.judge\\..*$" "^oj\\.judge\\..*$" "^oj\\.judge\\..*$"'
unset OJ_BOOT_USER OJ_BOOT_PASSWORD
docker pull python:3.12.12-slim-bookworm
oj up -d --build --wait
oj ps
curl -fsS "http://127.0.0.1:8080/api/health/ready"
oj exec -T rabbitmq rabbitmqctl list_queues -p / name consumers messages_ready messages_unacknowledged
```

从仓库根目录执行，HTTP 端口按 `OJ_HTTP_PORT` 调整。重复启动直接使用 `oj up -d --wait`。代理仅向授权网络开放 TLS 443，同源转发 UI 和 API。后端只绑定回环。MySQL、Redis、MongoDB、AMQP、RabbitMQ 管理端口及 Worker 均无宿主机端口映射。反向代理请求体限制须覆盖应用允许的代码和测试用例大小。

## 健康、日志和停止

探针检查 MySQL、Redis、MongoDB、RabbitMQ 和后端就绪。Worker 探针确认 Docker 引擎可达，验收时另外核对真实队列消费者和正式提交。每服务日志最多保留三段、每段 10 MB。需留存的日志和模型审计数据放在受控目录。

```bash
oj ps
oj logs --since 30m --tail 200 backend judge-worker rabbitmq
oj stop
oj up -d --wait
oj down
```

普通 `down` 保留命名卷。使用 Compose 按依赖顺序停止服务，覆盖配置给 MySQL 留出 60 秒关闭窗口。MySQL 用 mysql-data，MongoDB 用 mongo-data 和 mongo-config，RabbitMQ 用 rabbit-data。Redis 的短期缓存与限流窗口可重建。

本机第一次直接并行停止容器时，MySQL 在默认等待时间后退出 137。设定 60 秒并改用 Compose 停机复验，MySQL 以 0 退出，OOMKilled 为 false。 [有序停机日志](evidence/m8-2026-12-06/linux/shutdown.log)

## 备份与恢复

进入维护窗口，暂停提交，确认判题队列的待消费和未确认数均为 0，并核对 MySQL 未终结任务、待投递 Outbox 和诊断补偿。停后端和 Worker 后再导出快照。备份包含学生代码、诊断和可能的密码哈希，应加密保存并限制访问。

```bash
umask 077
backup=/secure/oj/backups/$(date +%Y%m%d-%H%M%S)
mkdir -p "$backup"
oj stop backend judge-worker
oj exec -T mysql sh -ec 'export MYSQL_PWD="$MYSQL_ROOT_PASSWORD"; exec mysqldump -uroot --single-transaction --no-tablespaces --set-gtid-purged=OFF "$MYSQL_DATABASE"' > "$backup/mysql.sql"
oj exec -T mongodb sh -ec 'exec mongodump --authenticationDatabase admin --username "$MONGO_INITDB_ROOT_USERNAME" --password "$MONGO_INITDB_ROOT_PASSWORD" --db "$MONGO_INITDB_DATABASE" --archive --gzip' > "$backup/mongo.archive.gz"
oj exec -T rabbitmq rabbitmqctl export_definitions /tmp/oj-rabbit.json
oj cp rabbitmq:/tmp/oj-rabbit.json "$backup/rabbit.json"
(cd "$backup" && sha256sum mysql.sql mongo.archive.gz rabbit.json > SHA256SUMS)
oj up -d --wait backend judge-worker
```

在新项目和新卷先校验备份摘要，并按初始化步骤启动四项中间件和准备 RabbitMQ 运行账号。先恢复数据库再启动应用，保留原 Flyway 记录。RabbitMQ 定义不包含消息，排空后由后端重建队列。需要恢复 Broker 定义时，在隔离项目使用 `rabbitmqctl import_definitions` 并复查用户及权限。无法排空时要保存同时间点的整个停机 Broker 数据卷和 MySQL 快照。

```bash
(cd "$backup" && sha256sum -c SHA256SUMS)
oj exec -T mysql sh -ec 'export MYSQL_PWD="$MYSQL_ROOT_PASSWORD"; exec mysql -uroot "$MYSQL_DATABASE"' < "$backup/mysql.sql"
oj exec -T mongodb sh -ec 'exec mongorestore --authenticationDatabase admin --username "$MONGO_INITDB_ROOT_USERNAME" --password "$MONGO_INITDB_ROOT_PASSWORD" --nsInclude "$MONGO_INITDB_DATABASE.*" --archive --gzip' < "$backup/mongo.archive.gz"
oj up -d --wait
```

恢复后核对迁移版本、提交及 Outbox、用户和作业归属、题解发布版本、AI 报告和 MongoDB 诊断，复跑真实判题。应用升级失败时将升级前数据库快照与旧应用版本成对恢复。W1 完整历史迁移及回滚单独验收。

## 判题权限边界

Worker 使用专用 Linux Engine 的 Docker Socket 创建和管理判题容器。该 Socket 提供宿主机级管理能力，仅挂载至可信 Worker。学生容器使用 UID/GID 65534、无网络、只读根目录和独立匿名工作卷，限制 CPU、内存、进程、临时盘及输出。原生主机开放服务前确认默认 seccomp、资源限制和卷回收行为。 [判题架构](judge-architecture.md)
