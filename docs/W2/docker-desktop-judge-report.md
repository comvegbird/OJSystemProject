# W2 判题模块 Docker Desktop 实测

2026-12-06（UTC+8），在 Windows 11 的 Docker Desktop Linux 引擎运行。代码基线为 `rcf_w2` 的 `2d58c0a`，本轮修复了 `/work` 匿名卷的创建方式。端到端使用独立 Compose 项目 `ojw2desktop1206`，沙箱探针使用独立作用域 `ojw2desktop1206-probe`。

| 环境 | 实测版本或配置 |
| --- | --- |
| WSL / Ubuntu | WSL 3.0.5.0、Ubuntu 24.04.5 LTS、内核 `6.18.58.1-microsoft-standard-WSL2` |
| Docker | Desktop 4.101.0、Engine 29.10.1、Compose 5.8.1、`desktop-linux` |
| cgroup | Linux、`cgroupfs`、v2 |
| 判题镜像 | `python:3.12.12-slim-bookworm`，摘要前缀 `593bd06efe90` |

## 1. 镜像构建和容器启动

Worker 与后端镜像构建成功，四个中间件及后端就绪。重建后的 Worker 镜像 `d7844a6f4af2` 启动，连接 RabbitMQ 并消费任务。Docker 创建、启动和销毁真实判题容器。 [Compose 构建日志](evidence/desktop-judge-build-2026-12-06.log) · [Worker 重建日志](evidence/desktop-judge-worker-build-2026-12-06.log) · [端到端日志](evidence/desktop-judge-e2e-2026-12-06.log)

## 2. 正常程序编译和运行

通过学生提交 API 发送 Python 两数求和程序。沙箱执行 `compile(..., 'exec')` 做语法检查，再由隔离的 Python 子进程读取 stdin 并比较 stdout。提交 #1 获得 AC，三个测试点均通过，其中两个是隐藏测试点，学生诊断仅返回公开测试点。 [端到端日志](evidence/desktop-judge-e2e-2026-12-06.log) · [复用的判题断言](../../deploy/verify-w2-stage4.py)

## 3. 判题结果

真实提交经 API、MySQL Outbox、RabbitMQ、Worker 和 Docker 执行。每条终态与 MySQL 正式状态、Redis 状态和版本、MongoDB 诊断一致，判题任务版本均为 2，重试均为 0。 [端到端日志](evidence/desktop-judge-e2e-2026-12-06.log)

| 提交 | 实际运行的程序 | 预期与实测状态 | 判题耗时 |
| ---: | --- | --- | ---: |
| #1 | 读取输入并输出正确和 | AC | 18 ms |
| #2 | 输出错误答案 | WA | 17 ms |
| #3 | 休眠 3 秒 | TLE | 1,005 ms |
| #4 | 抛出 `ValueError` | RE | 17 ms |
| #5 | 含语法错误的函数定义 | CE | 无运行时间 |
| #6 | 在 64 MiB 内存限制下申请 256 MiB | MLE | 17 ms |

## 4. CPU、内存、进程数和运行时间

| 限制 | 生效证据 |
| --- | --- |
| CPU | 学生进程只允许使用一个逻辑 CPU。可信诊断通过 `docker exec` 在同一沙箱 cgroup 中启动两个分别绑定到不同 CPU 的负载，`cpu.max` 为 `100000 100000`，`nr_throttled` 增加 9，`throttled_usec` 增加 792,251 μs。 |
| 内存 | 直接提交的 256 MiB 申请被进程地址空间限制拦截，返回 MLE。可信诊断绕开学生进程的 `RLIMIT_AS` 继承，在同一 cgroup 另外申请并触碰 96 MiB，`memory.max=67108864`、`memory.swap.max=0`，进程退出码为 `-9`，`oom` 和 `oom_kill` 各增加 1。Worker 识别这次容器 OOM 并返回 MLE。 |
| 进程数 | 学生进程 `RLIMIT_NPROC` 为 32/32。可信诊断在同一 cgroup 中尝试有限数量的线程创建，`pids.current` 到 32 后下一次创建被拒绝，`pids.events` 的 `max` 增加 1。 |
| 运行时间 | 1,000 ms 限制下，直接调用真实 Worker 执行的休眠程序在 1,004 ms、忙循环在 1,007 ms 得到 TLE。端到端也验证了两类程序的 TLE。 |
| 输出和临时目录 | 70,000 字节输出触发 64 KiB 文件大小上限，得到 RE。16 MiB `/tmp` 在实际写满时返回 `ENOSPC`。 |

可信诊断和学生进程共用生产 Worker 创建的沙箱。诊断进程独立启动，便于单独触发 cgroup 上限并读取内核计数。 [沙箱日志](evidence/desktop-judge-sandbox-2026-12-06.log) · [探针源码](../../deploy/verify-w2-desktop-sandbox.py)

## 5. 网络、文件系统、权限和系统调用

| 检查 | 学生程序观察到的结果 |
| --- | --- |
| 网络 | 同一隔离测试网中的 HTTP 服务从测试驱动访问返回 200。学生沙箱只看到 `lo`，连接同一服务的 IP 返回 `ENETUNREACH`。 |
| 文件系统 | 向 `/etc` 创建文件返回 `EROFS`。向 `/work` 新建文件返回 `EACCES`，但可读取本题输入。输入与代码权限均为 `0444`。运行 `/tmp` 中自己的测试脚本返回 `EACCES`。容器配置和挂载记录显示 `/work` 是独立匿名卷，沙箱内没有 Docker Socket。 |
| 权限 | UID/GID 为 65534/65534，`CapEff` 与 `CapBnd` 为 0，`NoNewPrivs=1`，切换 UID 0 返回 `EPERM`。 |
| 系统调用 | `/proc/self/status` 显示 `Seccomp=2`，Engine 显示内置 seccomp 配置。无命名空间变更的 `unshare(0)` 返回 `EPERM`。 |

这些结果覆盖表中实际执行的边界操作。 [沙箱日志](evidence/desktop-judge-sandbox-2026-12-06.log)

## 6. 容器、工作卷和临时文件清理

实时采集的第二轮端到端测试包含 10 条提交和 14 个测试点。14 个容器的创建、启动、退出和销毁事件按 ID 对得上，14 个 `/work` 卷均有销毁事件。资源探针触发 OOM 后，直接查询对应容器和匿名卷均返回 `NotFound`。下一沙箱中找不到上一沙箱创建的 `/tmp` 文件，提交仍返回 AC。测试项目关闭后，项目和探针的容器、卷、网络以及悬空卷查询计数均为 0。 [端到端日志](evidence/desktop-judge-e2e-2026-12-06.log) · [沙箱日志](evidence/desktop-judge-sandbox-2026-12-06.log)

## 7. 失败原因、复测命令和日志

| 首轮现象 | 原因与复测 |
| --- | --- |
| 受限命令环境无法连接 Docker named pipe，WSL 查询报 `E_ACCESSDENIED` | 用获准访问的本机 Docker 和 WSL 重新核对，成功连接 Linux 引擎。 |
| 首次创建真实判题容器返回 HTTP 500，`mount denied: the source path "/work" doesn't contains colon` | Docker SDK 的 `volumes=['/work']` 走旧式挂载参数，Desktop 拒绝。改用 `Mount('/work', None, type='volume')` 后，Engine 建立匿名工作卷，Worker 可以复制题目文件、运行并删除容器与卷。 |
| 探针的早期尝试退出 | Docker SDK 7.1 的 `DockerClient` 无上下文管理协议，改用 `closing()`。压力用例确实触发了 cgroup OOM，预期判定从 AC 改为 MLE。两处修正均保留了原始失败日志和通过日志。 |
| 首轮端到端判题通过，事后查询只读到 8 个容器的生命周期事件 | 首轮查询结果不足以核对全部 14 个沙箱。复测期间实时订阅容器和卷事件，逐个核对 14 个容器和 14 个卷的销毁。 |

在 `OJsystem-rcf_w2` 目录用 PowerShell 执行。端到端脚本使用项目种子账号，向新的测试数据库提交程序。运行沙箱探针时使用独立测试项目和至少两个可用逻辑 CPU。

```powershell
$env:COMPOSE_PROJECT_NAME = 'ojw2desktop1206'
docker version
docker info --format 'Kernel={{.KernelVersion}} OSType={{.OSType}} CgroupDriver={{.CgroupDriver}} CgroupVersion={{.CgroupVersion}}'
docker compose version
wsl -d Ubuntu-24.04 -- uname -r
docker pull python:3.12.12-slim-bookworm
docker compose --progress plain up -d --build --wait --wait-timeout 180
docker compose --progress plain build judge-worker
docker compose up -d --no-deps --force-recreate judge-worker

@'
import runpy
s = runpy.run_path('deploy/verify-w2-stage4.py')
student = s['login']('student1')
s['check_verdicts'](student)
s['check_process_limits'](student)
'@ | python -u -
docker compose logs --no-color judge-worker
docker ps -aq --filter label=oj.judge.scope=ojw2desktop1206
docker volume ls -q --filter dangling=true
```

完整的事件采集命令和按 ID 核对的 Python 代码记录在端到端日志的 `Retest lifecycle` 段落。 [端到端日志](evidence/desktop-judge-e2e-2026-12-06.log)

```powershell
$scope = 'ojw2desktop1206-probe'
$image = 'ojw2desktop1206-judge-worker'
docker network create --internal $scope
try {
    docker run -d --name "$scope-peer" --network $scope --network-alias probe-peer --read-only --cap-drop ALL --security-opt no-new-privileges --user 65534:65534 $image python -B -m http.server 18191 --directory /tmp
    $probeEntry = 'cat > /tmp/verify-w2-desktop-sandbox.py && PYTHONPATH=/app python -B /tmp/verify-w2-desktop-sandbox.py'
    Get-Content -Raw -Encoding UTF8 deploy/verify-w2-desktop-sandbox.py | docker run --rm -i --name "$scope-runner" --network $scope -e "JUDGE_SANDBOX_SCOPE=$scope" -v /var/run/docker.sock:/var/run/docker.sock --entrypoint sh $image -c $probeEntry
    if ($LASTEXITCODE -ne 0) { throw 'Sandbox verification failed' }
} finally {
    docker rm -f "$scope-peer"
    docker network rm $scope
}
docker compose down --volumes
```

[Compose 构建与启动日志](evidence/desktop-judge-build-2026-12-06.log) · [Worker 修复前后构建日志](evidence/desktop-judge-worker-build-2026-12-06.log) · [端到端判题与 Docker 生命周期日志](evidence/desktop-judge-e2e-2026-12-06.log) · [沙箱探针和清理日志](evidence/desktop-judge-sandbox-2026-12-06.log)

同日后续运行补测了 Worker 强停后的闲置资源回收、RabbitMQ 重启和 MySQL/Redis 故障恢复。[异步判题与并发实测](async-reliability-report.md)
