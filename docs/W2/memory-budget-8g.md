# 8 GiB 内存预算与线程限制

日期：2026-12-17  
适用：主机 `ayanami-zytserver` 上 `oj-delivery` Compose 项目（`docker-compose.yml` + `deploy/compose.linux.yml`）

## 1. 容器内存上限

| 服务 | `mem_limit` | JVM / 进程参数 |
| --- | --- | --- |
| backend | 1280m | `-Xms128m -Xmx768m -XX:+ExitOnOutOfMemoryError` |
| judge-worker | 768m | `-Xms64m -Xmx384m -XX:+ExitOnOutOfMemoryError` |
| mysql | 768m | `--innodb-buffer-pool-size=256M --max-connections=100` |
| mongodb | 768m | `--wiredTigerCacheSizeGB 0.25` |
| rabbitmq | 512m | 默认 Erlang VM |
| redis | 192m | `--maxmemory 128mb --maxmemory-policy allkeys-lru --requirepass ...` |
| 合计 | 4288m | 留出系统与其他服务余量，满足 8 GiB 预算 |

## 2. 后端线程与连接

- `SERVER_TOMCAT_THREADS_MAX=50`，`server.tomcat.threads.min-spare=10`，`accept-count=100`。
- `SPRING_DATASOURCE_HIKARI_MAXIMUM_POOL_SIZE=10`，`minimum-idle=2`。
- `SPRING_THREADS_VIRTUAL_ENABLED=false`：不启用虚拟线程。
- 每个服务配置 `json-file` 日志轮转（10 MiB × 3）。

## 3. 验证

- `docker inspect` 核对各容器 `HostConfig.Memory` 分别为 1342177280 / 805306368 / 805306368 / 805306368 / 536870912 / 201326592 字节。
- 负载后 `docker stats` 均低于各自限额；公网 AC/WA/TLE/RE/CE/MLE 判题期间 backend 与 worker 稳定运行。
