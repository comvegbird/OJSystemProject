# W2 阶段 6 测试报告

2026-12-06 M8 补验更新见 [整体验收](m8-product-acceptance.md) · [六类真实 AI 测试](m8-ai-quality-report.md) · [三端截图及缺陷闭环](m8-ui-audit.md)。以下为各历史阶段记录。

2026-12-05（UTC+8）在 CNB 的 `ojw2stage6-real` 隔离项目实测。环境使用 Java 21、Docker 29.9.2-2、Compose v5.6.1、MySQL 8.0.46、Redis 7.4.12、MongoDB 7.0.48、RabbitMQ 3.13.7 和真实 Docker 判题 Worker。

| 测试套件 | 通过 | 失败 | 错误 | 跳过 |
| --- | ---: | ---: | ---: | ---: |
| Surefire 常规测试 | 6 | 0 | 0 | 0 |
| Failsafe 真实服务集成测试 | 5 | 0 | 0 | 0 |
| 合计 | 11 | 0 | 0 | 0 |

JaCoCo 0.8.16 行覆盖率为 **87.4%（774 / 886）**。业务服务包 89.6%，控制器 77.2%，Redis 90.0%，MongoDB 76.3%，Outbox 82.4%。[Maven 用例结果](evidence/stage6-maven-cases-2026-12-05.tsv) · [JaCoCo 原始 CSV](evidence/stage6-jacoco-2026-12-05.csv)

| 范围 | 实际结果 |
| --- | --- |
| W2F-01 至 W2F-04 | 登录、错误包封、W1 题库与历史、章节知识点、班级约束、作业截止与跨班权限通过。 |
| W2F-05 | 作业 #2 的提交 #1、#2、#3 得到 WA、AC、WA。个人完成状态保持 AC，教师统计为 1 人通过和 3 次提交。 |
| W2F-06 | 独立 MySQL 测试库 V1 → V3 保留已写入的题目，回滚用例的提交、任务、Outbox 及缓存均无残留。 |
| W2F-07、W2F-08 | 真实 Redis 并发计数为 1 至 10，API 返回 429 与 `Retry-After`，TTL 过期后重置；正式 AC 在缓存缺失时回填。 |
| W2F-09、W2F-10 | RabbitMQ 确认发布并增加消费 ACK，重复消息不改动结果。真实 AC 的 MongoDB 诊断重复回写仍为一份，学生只看到公开样例。 |
| W2F-11 | 打包后端重启后，提交 #1、#2、诊断和教师统计仍可查。 |
| W2F-12 | 双 Worker 的提交 #7、#8 同时处于 RUNNING，最终均为 AC。 |
| W2F-13 | Redis 停机时就绪探针返回 503，查询仍从 MySQL 返回正式 AC。 |

[CNB 测试日志](evidence/stage6-cnb-2026-12-05.log) · [中间件运行输出截图](evidence/stage6-runtime-2026-12-05.png)

## 问题闭环

| 范围 | 发现与修复 |
| --- | --- |
| C 后端 | 补齐教师按实际作业班级读取提交与诊断的权限、知识点关联接口及非法作业校验。 |
| B/C 数据与接口 | 补上 Redis 缓存未命中回填，使用 Redis 原子写入保护并发状态，并给部署提供独立就绪端点。 |
| F 部署 | 首次 Maven 验证成功，打包后冒烟因脚本参数拼接中断。修正后沿用同一测试项目和数据，只续跑后端重启、并行判题和故障回退。 |

RabbitMQ 暂停、不可路由、Worker 退出、死信、Docker 进程限制和 MongoDB 诊断补偿沿用阶段 4 的实际结果。学生端的 Redis 503 和 MongoDB 暂停保留阶段 5 浏览器证据。CNB rootless Docker 的宿主 cgroup 配额仍留待有相应能力的部署环境验证。阶段 7 的全员验收尚未执行。

2026-12-06 在本机 Docker Desktop 补充了 RabbitMQ 持久消息跨重启、依赖异常、Worker 强停后的闲置资源回收，以及分档并发测试。[异步判题与并发实测](async-reliability-report.md) · [本机判题与 cgroup 实测](docker-desktop-judge-report.md)

## W2 收尾补验

实验分支另外完成了领取后及 Confirm 后的多发布者接管、固定负载的 Worker 扩容诊断、约 15 分钟 450 条稳态测试，以及学生浏览器、教师和管理员 API 联调。两题作业完成率缺陷已在真实中间件上复现和修复。阶段 6 的用例数量及覆盖率沿用原始运行结果。目标原生 Linux 及全员现场验收仍待执行。[收尾报告](closeout-report.md) · [分段性能](judge-performance-report.md) · [Issue #7 清单](acceptance-issue-7.md)

## 三端业务回归

2026-12-06 在 Docker Desktop Linux VM 的独立 Compose 项目完成。业务项目使用原先已通过判题测试的 Worker 镜像，实际运行 MySQL 8.0.46、Redis 7.4.12、MongoDB 7.0.48、RabbitMQ 3.13.7、Spring Boot 和真实 Chrome 158。本轮正常业务提交数以日志为准，沿用前轮判题压力及安全测试证据。[部署与正式记录](evidence/business-2026-12-06/runtime.log)

| 检查 | 实测结果 |
| --- | --- |
| 修复前 HTTP | 沿用上轮镜像在隔离业务项目启动，作业提交清单、管理列表、教师和管理员页面均为 404。[基线日志](evidence/business-2026-12-06/baseline.log) |
| 教师从录题到发布 | Chrome 实际建章、编辑知识点、建班改名、添加两名学生、录两题、替换用例、关联知识点、更新草稿并发布作业 #3。[章节](evidence/business-2026-12-06/chrome-final/teacher-knowledge.png) · [用例](evidence/business-2026-12-06/chrome-final/teacher-testcases.png) |
| 学生异步判题和历史 | 提交 #4 是 WA，#5、#6 是 AC。#5 在页面观测到 PENDING → RUNNING → AC。刷新后编号和结果保留。MySQL 状态一致，提交和诊断 Outbox 均为 SENT。[结果](evidence/business-2026-12-06/chrome-final/student-verdict.png) · [历史](evidence/business-2026-12-06/chrome-final/student-history.png) |
| 教师进度和提交筛选 | 两名学生两道题，只有一人通过全部题目时为 1/2、50%，当前成员明细分别为 2/2、0/2。按 WA 筛选并查看 #4 的真实代码与诊断。[完成率](evidence/business-2026-12-06/chrome-final/teacher-progress.png) · [作业提交](evidence/business-2026-12-06/chrome-final/teacher-submission.png) |
| 管理员用户、判题诊断 | Chrome 创建、停用、启用账号；管理员从全站列表查 #5 代码与诊断，见 1 个公开样例和 1 个隐藏测试点的判定摘要。学生对同一提交只读到公开项。[账号](evidence/business-2026-12-06/chrome-final/admin-users.png) · [诊断](evidence/business-2026-12-06/chrome-final/admin-diagnostics.png) |
| 权限及截止 | 草稿对学生 404，班外学生和教师请求作业、提交及诊断 403，学生花名册请求 403，班外教师直读私题 404、在自己班级作业引用该私题 400。逾期正式提交 409，课后练习 #7 实际 AC，教师访问 403，作业统计仍为 0。[浏览器和 API 记录](evidence/business-2026-12-06/chrome.log) · [课后练习](evidence/business-2026-12-06/chrome-final/student-late-practice.png) |
| Maven 回归 | Surefire 6 项和 Failsafe 6 项通过。覆盖 W1 核心、用户和角色、系统管理员转让、MySQL V1 → V4、作业提交与练习隔离、限流、真实队列及 MongoDB 公开投影。[Maven 日志](evidence/business-2026-12-06/maven-verify.log) |
| 学生专项回归 | 复跑阶段 5 的正常浏览器场景，验证章节过滤、离开后停止轮询、刷新恢复、终态停止查询、练习 WA、390 px 视口及 401 会话重置。故障注入沿用历史报告。[学生回归](evidence/business-2026-12-06/student-regression.log) |
| AI 契约 | 从真实 #4 与后续 #5 抽取字段，JSON Schema 验证通过并拒绝额外诊断字段和 SYSTEM_ERROR 输入。[聚合样本](evidence/business-2026-12-06/chrome-final/ai-input-from-real-submission.json) · [验证记录](evidence/business-2026-12-06/ai-schema.log) |

## 三端补充复验

2026-12-06 在同一隔离 Compose 业务项目重建 Java 后端。Chrome 158 使用独立浏览器会话访问三个工作区，连接原有单 Worker 与真实中间件。保留原生 Linux 和全员验收为独立待办。 [四项中间件就绪](evidence/business-recheck-2026-12-06/readiness.json) · [容器和数据库对照](evidence/business-recheck-2026-12-06/runtime.log)

| 检查 | 结果 |
| --- | --- |
| 原 404 路径 | 同一真实后端上，教师和管理员工作区、作业提交列表、用户管理、全站提交列表均返回 200。合法的管理详情返回 AC，班外学生查作业提交、教师查全站用户仍返回 403。[回归探测](evidence/business-recheck-2026-12-06/routes.log) |
| 教学业务闭环 | 教师新建章节、知识点、班级、公开及班级题，编辑用例并发布作业 #8。学生的正式提交 #10、#11、#12 分别为 WA、AC、AC，#11 经过 PENDING → RUNNING → AC。教师看见两人进度 2/2 与 0/2，班级完成率 1/2、50%。[教师进度截图](evidence/business-recheck-2026-12-06/chrome/teacher-progress.png) · [学生判定截图](evidence/business-recheck-2026-12-06/chrome/student-verdict.png) |
| 角色隔离与诊断 | 班外教师和学生访问作业、提交和诊断均被拒。学生只读公开样例。任课教师读公开和隐藏测试点摘要。管理员从全站列表读取 #11 的诊断及代码，并从工作区创建账号、切换状态和分配课程。[Chrome 日志](evidence/business-recheck-2026-12-06/chrome.log) · [管理员诊断截图](evidence/business-recheck-2026-12-06/chrome/admin-diagnostics.png) |
| 作业截止与旧业务回归 | 逾期正式作业提交 409，课后练习 #13 实际 AC，作业 #9 的正式提交数仍为 0。同一公开题的自主提交 #14 为 WA、#15 为 AC，刷新后保留。[课后练习截图](evidence/business-recheck-2026-12-06/chrome/student-late-practice.png) · [W1 历史截图](evidence/business-recheck-2026-12-06/chrome/student-w1-public-history.png) |
| Maven 集成 | Surefire 6 项、Failsafe 6 项，全通过。实库验证 W1 默认 PBKDF2 格式登录，并在诊断测试中加入历史文档额外字段的测试值，验证只有管理员可读。[Maven 日志](evidence/business-recheck-2026-12-06/maven-verify.log) |
| 学生端专项 | Chromium 159 复验课程、知识点过滤、离开停止轮询、刷新恢复、终态停止查询、390 px 视口和 401 会话重置。真实 #16 AC、#17 WA。[专项日志](evidence/business-recheck-2026-12-06/student.log) |
| AI 数据契约 | 用真实 WA #10、后续 AC #11 的聚合验证输入。输出报文使用验证夹具。Draft 2020-12 测试拒绝内部编号、诊断额外字段、SYSTEM_ERROR 和模型直接返回的题号。[真实聚合](evidence/business-recheck-2026-12-06/chrome/ai-input-from-real-submission.json) · [Schema 日志](evidence/business-recheck-2026-12-06/ai-schema.log) |

## 优秀题解真实验收

2026-12-06 在独立 Docker Desktop 项目 `ojw2reference1206` 使用 MySQL 8.0.46、单个真实 Worker 和 Chrome 158.0.8127.108。测试按真实时间等到作业 #2 于北京时间 20:00 截止。各角色使用独立浏览器会话。 [Compose 日志](evidence/reference-solutions-2026-12-06/docker-up.log) · [业务日志](evidence/reference-solutions-2026-12-06/chrome.log)

| 场景与故事 | 实测结果 | 证据 |
| --- | --- | --- |
| 教师录题和发布作业（W1 US-01、W2 教师故事） | 教师在浏览器建班级题 #3 和公开题 #4，发布关联章节的作业 #2 | [发布作业](evidence/reference-solutions-2026-12-06/chrome/teacher-published-assignment.png) |
| 学生正式提交与评判（W1 US-02/03） | 浏览器提交得到真实 WA #1、AC #2，与 MySQL 正式结果一致 | [AC 截图](evidence/reference-solutions-2026-12-06/chrome/student-ac-verdict.png) · [数据库](evidence/reference-solutions-2026-12-06/database-after-restart.tsv) |
| 教师筛选候选、引用和编辑版本（Issue #5） | 同题正式 AC 只返回 #2，错误提交和不同题目的引用返回 400，含私有来源的发布返回 409。编辑 V2 后仍发布 V1，旧版本写入返回 409 | [候选详情](evidence/reference-solutions-2026-12-06/chrome/teacher-candidate-detail.png) · [版本历史](evidence/reference-solutions-2026-12-06/chrome/teacher-version-history.png) |
| 教师发布同题两种策略（Issue #7） | 题解 #2 为内置函数，#3 为直接计算，均发布 V1。重复发布保持开放时间，撤回后可重新发布 | [教师参考库](evidence/reference-solutions-2026-12-06/chrome/teacher-library.png) |
| 学生查看和筛选同题多解（Issue #4、#7） | 开放后读到两份。策略、标签、组合过滤及分页总数匹配。详情展示思路、两项复杂度、参考代码和点评 | [学生列表](evidence/reference-solutions-2026-12-06/chrome/student-two-solutions.png) · [内置求和](evidence/reference-solutions-2026-12-06/chrome/student-solution-1.png) · [解包后相加](evidence/reference-solutions-2026-12-06/chrome/student-solution-2.png) |
| 学生越权写入 | 创建、编辑、发布、撤回和教师版本接口均返回 403。班外教师的越权读写均返回 404 | [HTTP 断言](evidence/reference-solutions-2026-12-06/chrome.log) |
| 未开放及未授权数据 | 截止前列表为空、详情为 404。未授权的列表和详情、私有草稿、猜测编号及撤回后的详情均经过拒绝断言。已发布详情仅包含教学字段 | [截止前](evidence/reference-solutions-2026-12-06/chrome/student-before-deadline.png) · [班外访问](evidence/reference-solutions-2026-12-06/chrome/student-outside-scope.png) |
| 刷新和服务重启 | 重启后端及 MySQL 后，库内导出前后一致。新 Chrome 会话能读两份发布版本，私有草稿仍为 404 | [重启日志](evidence/reference-solutions-2026-12-06/restart.log) · [重启后浏览器日志](evidence/reference-solutions-2026-12-06/chrome-restarted.log) · [重启前数据库](evidence/reference-solutions-2026-12-06/database-before-restart.tsv) |

通过型与教学对照分类已入库，缺少独立 AC 证据的通过型发布实测为 409。学生代码授权、无截止作业及公开题在作业内的开放仍待确认。自主练习的独立公开题解和未来开放时间均已实测。 [规则和保留项](reference-solutions-design.md) · [日志](evidence/reference-solutions-2026-12-06/chrome.log)

### W1 兼容与 V5 迁移

Maven 8 项单元测试及 1 项定向实库集成测试通过。覆盖旧 Python PBKDF2 的 Unicode 和长密码、错误密码、无效摘要、迭代上限、BCrypt 独立盐及新密码字节上限。定向实库迁移在专用 MySQL 库完成 V1 → V4 → V5，核对既有题目及作业题目关系。首次迁移测试与业务部署共用 Redis 逻辑库，提交编号重合使回滚后的缓存断言读取到业务 WA，切换至独立 Redis 逻辑库后通过。 [首次运行](evidence/reference-solutions-2026-12-06/migration-shared-redis-attempt.log) · [通过记录](evidence/reference-solutions-2026-12-06/migration.log)

W1 完整迁移仍需脱敏历史库核对用户、角色、题目、提交、诊断和管理员归属，以及备份回退演练。排行榜、批量录题和旧前端扩展的兼容范围由 A/C/F 确认。底层、安全和性能验收引用既有报告。

### AI 错题数据复核

真实 WA #1 和 AC #2 的聚合包含题面、知识点 #4、正式失败、公开样例诊断、有序订正及同知识点的授权练习题 #4。模型输入白名单和输出测试样例通过 Schema 校验。 [聚合样本](evidence/reference-solutions-2026-12-06/chrome/ai-input-from-real-submission.json) · [Schema 结果](evidence/reference-solutions-2026-12-06/ai-contract.log)
