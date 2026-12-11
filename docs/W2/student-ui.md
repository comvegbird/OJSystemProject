# W2 学生端

M8 的原生编辑器增加 Python 高亮，错题复盘增加行差异和知识点去重，练习反馈保留正式判定文字。测试覆盖真实提交、刷新恢复、窄屏、加载及重试。 [三端 UI 对照](m8-ui-audit.md) · [学生 Chrome 回归](evidence/m8-2026-12-06/after/student-regression.log)

学生端由 Spring Boot 同源提供，入口为 `/ui/`。使用开发种子账号 `student1` 和 `student2` 可以浏览《算法设计与分析》课程和班级作业。

| 页面 | 使用方式 |
| --- | --- |
| 我的课程 | 查看所属班级、待完成作业与累计通过题数。进入课程后可打开章节，按知识点筛选真实题目。 |
| 作业 | 查看作业所属章节、截止时间、每题状态和个人完成进度。进入题目后提交会携带作业编号。 |
| 题库 | 通过关键词、难度、标签筛选公开题目。题目详情展示题干、资源限制和公开样例。自主练习与作业分别保存草稿。 |
| 提交记录 | 按评测状态、题号、作业查看自己的记录，可打开原始代码、正式结果和诊断。 |

## 错题本统计

错题本顶部读取 `GET /api/me/mistakes/stats`，展示学习概览和三类图表：

- 概览指标：待订正、已订正、订正率、失败提交数、涉及知识点数，并附一条订正进度条。
- 错题类型环形图：按失败提交次数统计 WA、TLE、MLE、RE、CE，每次失败提交只归一类；失败少于 3 次时不显示。
- 刷题记录折线图：最近 30 天按 UTC 日聚合的通过与失败提交数，缺失日补零。
- 知识点条形：按错题数取前 8 个知识点，区分待订正与已订正，点击可按该知识点筛选列表。

图表用 CSS 和 SVG 实现，不引入图表库；颜色使用主题变量，深色主题下自动换色；每张图都带 `aria-label` 文字替代。统计接口不可用时列表照常显示，没有错题的账号只显示全零概览。

## 主题与字体

三端共用 `frontend/shared/workspace.css` 的色板变量，深色主题由 `:root[data-theme="dark"]` 覆盖。`frontend/shared/theme.js` 在首屏渲染前同步设置 `data-theme`：未手动选择时跟随 `prefers-color-scheme`，点击顶栏开关后写入 `localStorage` 的 `oj_theme`；系统主题变化时，只要没有手动选择就继续跟随。

字体自托管在 `frontend/shared/fonts/`，均为 SIL OFL 1.1 的拉丁子集可变字体：标题 Bricolage Grotesque、正文 IBM Plex Sans、代码 JetBrains Mono，合计约 126 KB，经 `/assets/fonts/` 提供，不依赖外部 CDN；中文仍使用系统字体栈。

## 编辑器与代码

- 编辑器保留原生文本框与草稿语义，增加 Tab 缩进、Shift + Tab 取消缩进（支持多行选区）和 Esc 退出焦点；Ctrl/Cmd + Enter 直接提交。
- 缩进优先用 `execCommand('insertText')` 保留撤销栈，不可用时回退到 `setRangeText` 并补发 `input` 事件，避免高亮和草稿不同步。
- 高亮重算按 `requestAnimationFrame` 合并，连续输入不再逐次全量重绘。
- 提交成功、判题终态和诊断渲染时各滚动一次结果区，避免内容变高后被顶出视口；`prefers-reduced-motion` 下不做平滑滚动。
- 题解参考代码、提交详情代码和错题本原文提供“复制代码”按钮；行差异视图不提供复制，避免带出行号。

## 窄屏与入口

- 390 px 下表格不再压缩列，改为在可聚焦的表区内横向滚动，表头保持单行。
- 学生登录页不再提供教师端与管理员端入口。

## 提交和结果

- 源代码草稿按用户、题目与作业保存在当前浏览器。正式提交及历史以服务端记录为准。
- 提交成功后页面显示真实编号。初始轮询每 2 秒执行一次，长时间等待后逐步放慢。离开页面会取消轮询，刷新详情会按 URL 中的编号恢复查询。
- 收到 HTTP 429 时显示服务端 `Retry-After` 给出的等待时间。HTTP 503 时可在服务恢复后手动提交。两种情况下都保留编辑内容。
- 正式结果先于诊断展示。诊断到达后显示公开样例、可测量的耗时、内存和允许公开的错误说明。诊断暂缺时仍可以查看正式结果。

## 浏览器验收

验收脚本 [verify-w2-stage5.py](../../deploy/verify-w2-stage5.py) 使用 Playwright 1.64.1 和 Chromium，通过真实后端请求创建开发测试作业。默认目标为 Compose 网络中的 `http://backend:8080`，可用 `OJ_BROWSER_BASE` 指定隔离环境。截图目录由 `OJ_BROWSER_EVIDENCE` 指定，默认为 `/evidence`。

先启动一套独立的 W2 Compose，再用运行在同一网络的 Chromium 执行脚本。正常场景可直接运行，其余场景需要对应的真实故障条件。

```bash
export COMPOSE_PROJECT_NAME=ojw2stage5
docker compose up -d --build --wait
docker build -f - -t ojw2stage5-playwright deploy <<'EOF'
FROM mcr.microsoft.com/playwright/python:v1.64.1-noble
RUN pip install --no-cache-dir playwright==1.64.1
COPY verify-w2-stage5.py /suite/verify-w2-stage5.py
EOF
docker volume create ojw2stage5-browser-evidence
docker run --rm --init --ipc=host --network ojw2stage5_default \
  -v ojw2stage5-browser-evidence:/evidence ojw2stage5-playwright \
  python -u /suite/verify-w2-stage5.py normal
```

Compose 会把静态文件随 Spring Boot 镜像构建。在 Docker 中更新前端后，通过 `docker compose up -d --build backend` 更新页面。

| 场景参数 | 验收条件 |
| --- | --- |
| `normal` | 所有中间件在线，开发种子和 Worker 就绪。覆盖课程筛选、作业权限与截止、异步状态、诊断和历史。 |
| `rate-limit` | 用 Redis 的真实限流键为开发学生账号建立已达上限的计数窗口。检查 HTTP 429 响应、剩余等待时间和草稿。 |
| `redis-outage` | 在独立项目内暂停 Redis。检查 HTTP 503 和刷新后的草稿。 |
| `mongodb-outage` | 在独立项目内暂停 MongoDB。检查真实判题结果与诊断暂缺提示。 |

依次验证中间件故障时，先通过 `/api/health` 确认上一个服务已恢复，再暂停下一个。阶段 5 的浏览器日志和截图见 [W2 开发进度](progress.md#阶段-5-浏览器验收)。

编辑器快捷键、复制代码、主题切换和错题本统计由 [verify-student-workspace.py](../../deploy/verify-student-workspace.py) 回归。它在宿主机直接对着本地 Compose 运行，默认目标 `http://127.0.0.1:8080`，需要本机已安装 Playwright 与 Chromium；断言全部对着接口计算，没有错题的账号也能跑。每次运行会真实提交一次代码，请指向开发环境。

```bash
python deploy/verify-student-workspace.py
```

在 Compose 网络内运行时设置 `OJ_BROWSER_BASE=http://backend:8080`；设置 `OJ_BROWSER_EVIDENCE` 才会输出截图。

题目页的“优秀题解”入口保留作业上下文。学生可按算法策略或标签筛选列表，查看发布版本的思路、复杂度、参考代码和点评。班级题解在作业截止且教师开放后可见。失败提交详情页提供“打开本题错题复盘”入口，可直接进入该题的 AI 分析与推荐练习。 [参考库接口](reference-solutions-design.md) · [浏览器证据](test-report.md#优秀题解真实验收)
