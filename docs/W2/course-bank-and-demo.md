# 算法课程题库与演示数据

本目录的题目、题面、程序和测试生成器为本项目编写。导入复用已有题目、教师、班级、作业、提交、题解和错题 API；没有新增数据库表。新增题目在学生端公开，演示数据使用带“【演示】”的名称、独立课程代码和带标记的提交代码。

## 隔离环境复现

以下命令在 PowerShell 中执行。它们创建独立的 Compose 项目、数据卷及 28188 端口，使用本地模拟模型；不会重置现有项目的数据卷。请在项目根目录执行。

```powershell
$env:COMPOSE_PROJECT_NAME = 'ojcoursebank'
$env:OJ_MISTAKES_PORT = '28188'
$env:JUDGE_SERVICE_TOKEN = python -c "import secrets; print(secrets.token_urlsafe(48))"
docker compose -p ojcoursebank -f docker-compose.yml -f deploy/compose.w3-mistakes.yml -f deploy/compose.w3-mistakes-mock.yml up -d --build --wait --scale judge-worker=4

$env:OJ_TEACHER_PASSWORD = '123456'
$env:OJ_ADMIN_PASSWORD = '123456'
$env:OJ_DEMO_PASSWORD = 'demo123456'
python -X utf8 deploy/course_bank/bootstrap.py --base http://127.0.0.1:28188 --demo
python -X utf8 deploy/course_bank/publish_lessons.py --base http://127.0.0.1:28188
python -X utf8 deploy/course_bank/verify_live.py --base http://127.0.0.1:28188 --mode mock
python -X utf8 deploy/course_bank/verify_ui.py --base http://127.0.0.1:28188
```

浏览器测试依赖 Python Playwright 和本机 Chrome；其余脚本只使用 Python 标准库。默认账号为项目开发种子账号；演示学生账号为 `course_demo_s01` 至 `course_demo_s05`，密码由 `OJ_DEMO_PASSWORD` 指定。脚本尊重现有限流和异步队列，首次生成 90 条真实判题记录需要等待。重复执行会核验并复用已有对象；请不要同时对同一数据库并发运行多个初始化进程。

判题内部接口返回隐藏数据，后端和 Worker 现在要求相同的至少 32 字符私有随机令牌，已公开的旧默认值不能使用。上述命令仅为当前 PowerShell 会话生成令牌；跨终端或重启复用时，应将其安全保存到私有 `.env`，并在重新部署前同步更换旧配置。令牌不要提交到仓库或发送给学生。

单独生成并校验题库数据：

```powershell
python -X utf8 deploy/course_bank/generate.py
python -X utf8 -m unittest discover -s deploy/course_bank -p 'test_*.py' -v
```

生成的 `deploy/course_bank/generated/` 包含隐藏输入和预期输出，已被 Git 忽略，只应由出题和运维人员读取，不应部署到前端静态资源目录或作为公开附件。实际学生 API 只返回公开样例。

需要导入现有环境时，先让该环境运行本次修改后的后端；隐藏输入上限从 10,000 提高到 500,000 字符。确认目标地址和教师、管理员账号后运行以下命令；省略 `--demo` 时只导入题库：

```powershell
$env:OJ_TEACHER_PASSWORD = '<教师密码>'
$env:OJ_ADMIN_PASSWORD = '<管理员密码>'
python -X utf8 deploy/course_bank/bootstrap.py --base http://127.0.0.1:8080
```

若也需要在现有环境创建演示数据，设置 `OJ_DEMO_PASSWORD` 后添加 `--demo --evidence deploy/course_bank/generated/live-demo-evidence.json`。要验证不调用 AI 的业务链路，可对相同地址运行 `verify_live.py --evidence deploy/course_bank/generated/live-demo-evidence.json --skip-ai`；只有显式指定 `--mode` 时验收脚本才会请求该环境配置的 AI 服务。运行 `--mode mock` 前应确认服务配置的是本地模拟模型。

管理员权限用于在写入前检查完整题库，包括其他教师的非公开题目；新增题目的所有者为指定教师（可用 `--teacher` 和 `--admin` 调整账号）。同名但标记或所有者不符、已有题面/公开样例/配置变化、或题解内容变化时脚本停止，不覆盖现有内容。API 不提供读取隐藏用例的接口，因此重跑时只能核对隐藏用例数量，不能验证已有隐藏内容的逐字节完整性。

演示课程代码为 `DEMO-ALGO-BANK-V1`；初始化会创建两个演示班、五个演示学生、两个演示作业及 90 个带 `OJ_COURSE_DEMO_V1` 标记的真实提交，并在没有现有知识点关联时为本课程新题建立演示知识点关联。不会插入或改写判题终态。验收脚本另建带 `OJ_COURSE_VERIFY_V1` 标记的提交，用于测试低效算法和 AI 推荐练习。

## 用例与题解

除皇后题外，每题 15 组：3 公开、4 普通隐藏、3 边界、3 特殊、2 大规模。皇后题的合法输入只有 1 至 12，因此使用 12 个互不重复的输入：3 公开、4 普通、2 边界、1 特殊、2 大规模。合计 267 组，其中公开 54 组、普通隐藏 72 组、边界 53 组、特殊 52 组、大规模 36 组。

`generate.py` 运行每题参考程序生成预期输出；231 个小样例通过穷举或其他独立算法复核，36 个大样例通过另一实现复核，例如树状数组与归并计数、Prim 与 Kruskal、队列松弛与 Dijkstra。随机数据使用固定种子。

五道代表题各有高效方法和小规模枚举/动态规划对照。`publish_lessons.py` 会先重新读取真实 AC 提交，核对题目和完整代码，再以教师本人编写的 `TEACHING_COMPARISON` 类型发布两种解法；低效方法明确标注仅供小规模教学。现有服务无论是否已有 AC 都拒绝发布 `ACCEPTED_REFERENCE` 类型，本次未绕过这一规则，也未把学生提交作为题解来源。

实际验收数据、问题清单和已知限制见 [验收记录](course-bank-acceptance.md)。

## 本次修改文件

- 题库内容与数据：`deploy/course_bank/catalog.py`、`cases.py`、`generate.py`、`oracles.py`、`oracles_large.py`；`deploy/course_bank/references/` 下的 `span.py`、`gcd.py`、`binary_search.py`、`distinct.py`、`max_subarray.py`、`activity.py`、`inversions.py`、`union_length.py`、`weighted_activity.py`、`knapsack.py`、`lis.py`、`coin_change.py`、`grid_paths.py`、`bfs.py`、`queens.py`、`dijkstra.py`、`mst.py`、`hamilton.py`。
- 导入与验收：`deploy/course_bank/bootstrap.py`、`publish_lessons.py`、`verify_live.py`、`verify_ui.py`、`test_bootstrap.py`、`test_lessons.py`。
- 后端及 Worker：`backend/src/main/java/com/oj/dto/ApiDtos.java`、`backend/src/main/java/com/oj/controller/InternalJudgeController.java`、`backend/src/main/resources/application.yml`、`judge-worker/worker.py`；新增 `backend/src/test/java/com/oj/controller/ProblemCaseValidationTest.java`、`InternalJudgeControllerTest.java`。
- 配置和既有验收脚本：`docker-compose.yml`、`.env.example`、`.gitignore`、`deploy/compose.stage6.yml`、`deploy/verify-w2-stage4.py`、`deploy/verify-w2-stage6.sh`；本机私有 `.env` 中仅轮换了判题令牌，不记录其值。
- 教师录题输入限制：`frontend/teacher/teacher.js`；未调整页面布局。
- 说明：`README.md`、`docs/W2/api-contract.md`、`docs/W2/judge-protocol.md`、`docs/W2/course-bank-and-demo.md`、`docs/W2/course-bank-acceptance.md`。
