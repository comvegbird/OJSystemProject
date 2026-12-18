# 安全加固说明（生产部署）

日期：2026-12-17

## 1. 公网入口

- 云端 Nginx 80 → 主机反向隧道 `127.0.0.1:18080`。
- Nginx 对 `/api/internal/` 与 `/internal/` 直接返回 404，携带真实 `X-Judge-Token` 也不转发。
- `/` 重定向到 `/ui/`，旧 `/app/` 入口 301 跳转到 `/ui/`。
- MySQL、Redis、MongoDB、RabbitMQ 在 Linux Compose 中全部 `ports: !reset []`，不暴露到宿主机或公网。

## 2. 密钥与账号

- 后端启动强制校验 `JUDGE_SERVICE_TOKEN` 为非空且至少 32 字符；后端与 Java Worker 共用。
- 生产私有 `.env`（0600）使用独立随机凭据：MySQL 应用/root、Redis 密码、MongoDB 管理员/应用账号、RabbitMQ 管理员/应用账号、`JWT_SECRET`、`JUDGE_SERVICE_TOKEN`。
- MongoDB 应用账号权限限定为目标库 `readWrite`；RabbitMQ 运行账号为独立无管理员标签账号。
- `admin`、`teacher1` 已轮换强口令；默认口令登录返回 401。新库初始化后需重复执行口令轮换。

## 3. 验证

- 公网 `/api/internal/judge/jobs/1` 与 `/start` 返回 404。
- 后端健康检查返回 database/redis/mongodb/rabbitmq 均为 UP。
- admin/teacher1 强口令登录成功，默认口令失败；学生端提交可正常判题。
- 详细验收记录见 [worker-w3-test-report.md](worker-w3-test-report.md)。
