# 判题 Worker 加固说明（rcf_w2 交付版）

日期：2026-12-17  
运行时：Java 21 / Spring Boot 3.3.5 / Maven / Docker  
学生程序运行时：`oj-judge-runtime:1.0` 多语言独立容器（Python 3.12 / gcc / g++ / OpenJDK 17）

## 1. 隔离执行

| 要求 | 实现 |
| --- | --- |
| 后端不执行学生代码 | 独立 Java Worker 进程，仅通过 RabbitMQ 领取任务 |
| 独立容器 | 每个测试点新建并销毁 Docker 容器 |
| 外网隔离 | `network_mode=none` |
| CPU/内存/时间 | 1 CPU、题目内存限制；Python/C/C++ 用 `RLIMIT_AS`，Java 用 `-Xmx` + 容器内存上限；`RLIMIT_CPU` + 墙钟超时 |
| 进程数/输出/磁盘 | `pids_limit=32`、64 KiB 输出上限、`RLIMIT_FSIZE`、`/tmp` 16 MiB tmpfs |
| 非 root/无特权 | `65534:65534`、`cap_drop=ALL`、`no-new-privileges` |
| 根文件系统 | 只读；`/work` 为匿名 volume，`/run/judge` 为可执行构建 tmpfs；不挂载宿主机目录 |
| 敏感信息 | 学生容器不挂载 Docker Socket、数据库密码或内部 token |
| 清理 | `finally` 删除容器并移除匿名 volume；定时清理带过期标签的遗留容器 |

## 2. 消息、租约与重试

- 主队列 `oj.judge.exchange` → `oj.judge.queue`（`judge.execute`），死信 `oj.judge.dlx` → `oj.judge.dlq`。
- 手动 ACK、Prefetch=1；格式错误消息 NACK 进入 DLQ；重复/过期消息在 `start` 返回空执行令牌时直接 ACK。
- `start` 携带 `attempt` 领取 `executionToken` 和 300 秒租约；心跳与样例进度定期续约。
- 执行失败调用 `/retry`，由后端延迟重投；最多 3 次，耗尽后后端把 `judge_job` 与 `submission` 置为 `SYSTEM_ERROR` 并投递死信。
- 409 表示租约丢失或已有终态结果，Worker 停止执行并 ACK，迟到结果不会覆盖正式结果。
- 学生程序计时仅包裹容器内学生代码，编译耗时单独统计；`CE/WA/RE` 不进入重试。
- 支持 Python、C、C++、Java；C/C++ 由 gcc/g++ 编译，Java 自动识别 public class 文件名并由 javac 编译后在隔离容器内运行。

## 3. 验证

- Worker 单元测试与 `DockerExecutorIT`（真实 Docker）通过，覆盖 AC/WA/TLE/RE/CE/MLE、非 root、无网络、输出上限和清理。
- 公网提交链路、内部接口 404、admin/teacher 强口令登录与死信收口记录见 [worker-w3-test-report.md](worker-w3-test-report.md)。
- 生产资源限制见 [memory-budget-8g.md](memory-budget-8g.md)，安全配置见 [security-hardening.md](security-hardening.md)。
