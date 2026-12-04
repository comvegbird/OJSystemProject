# W2 单人实施路径

> 本仓库当前位于实验分支 `rcf_w2`，仅供提前实现与测试，不得合并到主分支。

阶段状态、现有问题与实测记录见 [W2 开发进度](progress.md)。

## 路径

1. 目录与契约冻结。
2. 最小真实链路：Maven 骨架 + Compose + 最小数据层 + 登录/题目/提交 + RabbitMQ/Worker + Redis/MongoDB + 前端轮询。
3. 补全数据层。
4. 补全后端业务。
5. 加固判题系统。
6. 补全学生端。
7. 测试与部署收口。
8. 按 Issue #7 验收。

## 技术决策

- 后端：Java 21 / Spring Boot 3 / Maven / MyBatis / Flyway。
- Worker：第一周判题代码为 Python，且 Issue #3 允许在教师许可时复用，因此 Worker 使用 Python + pika + Docker SDK。
- 首版语言：Python。
- 中间件：MySQL 8、Redis 7、MongoDB 7、RabbitMQ 3.13。
- 前端：保留 HTML/JavaScript 技术栈，不引入构建工具。

## 完成定义

- 一条 AC 和一条 WA 必须经过真实 MySQL、RabbitMQ、Redis、MongoDB 和 Docker 执行。
- 所有 P0 验收项必须有实际运行证据；不得用 mock 冒充真实实现。
- P1 功能在 P0 通过后再做。
