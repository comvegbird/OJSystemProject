# rcf_w2 改动说明：做题体验、三端深色主题、错题本统计与仪表盘合并

分支 `rcf_w2`，基点 `3a0fc65`。四笔提交，前两笔是 2026-12-11 的本轮开发，后两笔是 2026-12-12 与学生端仪表盘分支的合并。

| 提交 | 说明 | 规模 |
|---|---|---|
| `04c1d91` | `feat: 学生端做题体验、三端深色主题与错题本统计` | 25 个文件，+961 / −56 |
| `6a1ec77` | `test: 补充学生端工作区浏览器回归脚本` | 3 个文件，+186 / −1 |
| `483c834` | 合并 `ui/student-dashboard-refresh` | 65 个文件，+2990 / −70（含仪表盘分支的三笔） |
| `6ca5397` | `test: 学生端路由巡检覆盖仪表盘新增入口` | 1 个文件，+2 / −1 |

本轮开发合计 28 个文件，其中 9 个是新增文件，内容分四块：做题主链路、三端深色主题与字体、错题本统计、回归脚本。合并部分见第三节。

## 一、本轮开发的文件清单

### 后端（5 个）

| 文件 | 改了什么 |
|---|---|
| `backend/src/main/java/com/oj/ai/MistakeDtos.java` | 新增 `Totals`、`VerdictCount`、`DayCount`、`KnowledgeStat`、`Stats` 五个 record |
| `backend/src/main/java/com/oj/ai/MistakeService.java` | 新增 `stats(userId, days)`：错误类型零填充、按 UTC 日补零的时间序列、知识点聚合、概览总数；`days` 限制 1–365 |
| `backend/src/main/java/com/oj/controller/MistakeController.java` | 新增 `GET /api/me/mistakes/stats` |
| `backend/src/main/java/com/oj/mapper/MistakeMapper.java` | 新增 `RANKED` 常量、`VerdictRow` / `DayRow` / `KnowledgeRow` 三个 record，以及 `failureCounts`、`dailyCounts`、`knowledgeStats`、`submissionCount` 四个查询 |
| `backend/src/test/java/com/oj/ai/MistakeServiceTest.java`（新增） | 两个用例：缺失类型与日期的零填充、越界 `days` 校验 |

### 前端共享（8 个）

| 文件 | 改了什么 |
|---|---|
| `frontend/shared/workspace.css` | 三个 `@font-face`、字体栈变量、色板变量化、深色调色板、主题开关样式、过渡动效 |
| `frontend/shared/theme.js`（新增） | 首屏渲染前设置 `data-theme`、开关接线、`localStorage` 持久化、未手动选择时跟随系统 |
| `frontend/shared/code.js` | 编辑器 Tab / Shift+Tab 缩进与 Esc 退出焦点、高亮按帧合并、`copyText` 与 `codeWithCopy` |
| `frontend/shared/code.css` | 硬编码色值改用变量、复制按钮样式 |
| `frontend/shared/staff.css` | 硬编码色值改用变量 |
| `frontend/shared/fonts/*.woff2`（新增 3 个） | Bricolage Grotesque、IBM Plex Sans、JetBrains Mono 的拉丁子集可变字体，合计 127,460 字节 |
| `frontend/shared/fonts/LICENSE-*.txt`（新增 3 个） | 三个字体的 SIL OFL 1.1 授权文本 |

### 前端学生端（4 个）

| 文件 | 改了什么 |
|---|---|
| `frontend/student/index.html` | 引入 `theme.js`、顶栏加主题开关、登录页移除教师端与管理员端入口 |
| `frontend/student/student.js` | Ctrl+Enter 提交、`reveal()`（提交、判题终态、诊断渲染各滚动一次）、`settled` 类、三处复制按钮、失败提交改为错题复盘入口、作业列表与提交记录减少多余请求 |
| `frontend/student/student.css` | 表格最小宽度 34rem 与表头不换行、编辑器提示、入场与落定动效、图表样式与图表色变量（含深色） |
| `frontend/student/mistakes.js` | 统计区：概览指标、错误类型环形图、刷题记录折线、知识点条形；统计接口不可用时列表照常渲染 |

这三个学生端文件在合并后又被仪表盘分支改写，最终状态见第三节。

### 前端教师端与管理员端（2 个）

`frontend/teacher/index.html`、`frontend/admin/index.html`：引入 `theme.js`、顶栏加主题开关。

### 文档（3 个）

| 文件 | 改了什么 |
|---|---|
| `docs/W2/api-contract.md` | 新增统计接口的契约说明 |
| `docs/W2/student-ui.md` | 新增「主题与字体」「编辑器与代码」「窄屏与入口」「错题本统计」四节，修正过期的错题分析描述，补回归脚本运行方式 |
| `docs/W2/m8-ui-audit.md` | 新增「M8 之后的界面改动」UI-07 至 UI-13 |

### 脚本（1 个）

`deploy/verify-student-workspace.py`（新增，177 行）：学生端工作区的浏览器回归，沿用 `deploy/` 现有的环境变量约定。

## 二、本轮开发改了什么、为什么

### 1. 做题主链路

- **Tab 缩进**：原来按 Tab 会把焦点跳走，写 Python 只能手打空格。现在 Tab 缩进、Shift+Tab 反缩进，支持多行选区；因为捕获了 Tab，加了 Esc 退出焦点供键盘用户离开编辑器。
- **撤销栈**：缩进优先用 `execCommand('insertText')`，不可用时回退 `setRangeText` 并补发 `input` 事件，否则高亮和草稿会不同步。
- **高亮性能**：原来每次输入全量重绘，现在按 `requestAnimationFrame` 合并。
- **结果可见性**：提交后结果区自动滚入视口。原来只在提交时滚一次，但判题结果和诊断到达后内容变高，会把底部顶出视口，所以改成提交、判题终态、诊断渲染各滚一次。
- **复制代码**：题解参考代码、提交详情、错题本原文加了复制按钮；行差异视图不加，避免复制出行号。
- **窄屏表格**：原来 390px 下压缩列、表头逐字竖排、时间列被挤出且无滚动提示；现在表格最小宽度 34rem，在可聚焦表区内横向滚动。
- **过期文案**：失败提交详情原来写着"分析与推荐将在后续迭代开放"，但智能错题本已经上线，改成进入该题错题复盘的入口。

### 2. 三端深色主题与字体

- **色板变量化**：四个 CSS 文件里的硬编码色值全部收敛成变量，深色主题由 `:root[data-theme="dark"]` 覆盖。
- **触发方式**：跟随系统 `prefers-color-scheme`，顶栏开关可手动切换并写入 `localStorage`；`theme.js` 在 head 里同步加载，避免首屏闪白。
- **字体**：自托管三个 OFL 可变字体的拉丁子集，标题、正文、代码各一套，中文仍用系统字体栈，不依赖外部 CDN。
- **动效**：面板入场、判题落定高亮，都包在 `prefers-reduced-motion: no-preference` 里。
- **登录页**：学生登录页不再暴露教师端与管理员端入口。
- **减少请求**：作业列表只为有作业的课程拉章节；提交记录页在没有作业来源记录时不再拉作业列表。

合并后学生端的色板被仪表盘分支的蓝色设计系统覆盖，机制仍是这一套，详见第三节。

### 3. 错题本统计

新增 `GET /api/me/mistakes/stats?days=30`，一次返回四类聚合：

- `totals`：错题数、待订正、已订正、涉及知识点数、失败提交数、可见提交数。
- `verdicts`：按**失败提交次数**给 WA / TLE / MLE / RE / CE，每次失败提交只归一类，缺失补零。
- `timeline`：最近 `days` 天按 UTC 日聚合的通过与失败提交数，缺失日补零。
- `knowledgePoints`：按错题数降序的错题数、待订正、已订正、失败次数。

只返回聚合计数，不带代码正文，沿用现有可见性规则。

口径上有一个关键决定：**饼图按失败提交次数统计，而不是按错题数**。现有的 `verdict` 筛选是 `EXISTS` 语义，同一道题既有过 WA 又有过 TLE 时会同时命中两类，按错题数画饼图会超过 100%。

前端在错题本顶部展示概览指标、错误类型环形图、刷题记录折线图和知识点条形（点击可按该知识点筛选）。图表用 CSS 和 SVG 实现，不引入图表库；颜色走主题变量；每张图带 `aria-label`；失败少于 3 次时不画环形图；统计接口不可用时列表照常显示。

### 4. 回归脚本

`deploy/verify-student-workspace.py` 覆盖 9 项：主题切换与持久化、编辑器缩进与焦点退出、Ctrl+Enter 提交与结果可见、复制按钮、两个账号的错题本统计对接口、三端深色主题巡检。断言全部对着接口计算，不依赖固定数据量，没有错题的账号也能跑。合并后学生端路由巡检补上了 `#home` 与 `#assignments`。

## 三、与 `ui/student-dashboard-refresh` 的合并（2026-12-12）

仪表盘分支做了三轮学生端改版：默认路由改为 `#home`、侧边栏导航、学习首页（指标卡、课程卡、待办作业、最近提交）、骨架屏、吸顶做题右栏、筛选重置、难度徽章配色。它同时带了判题令牌加固、`deploy/course_bank/` 课程题库脚本和 `docs/W2/` 下的验收文档。

git 只有 2 个文件存在文本冲突，但语义上有四处会互相打架，按下面的取舍解决：

| 冲突 | 取舍 |
|---|---|
| 两套深色主题机制（`theme.js` 的 `<html data-theme>` 对学生端私有的 `body.theme-dark`，共用同一个 `localStorage` 键） | 统一到 `theme.js`。删除 `student.js` 的 `applyTheme()` / `ensureThemeToggle()`，`student.css` 的 `body.theme-dark` 规则改写为 `:root[data-theme="dark"]`，并补齐学生端消费但未覆盖的 8 个蓝色 token |
| 错题本两套概览（统计接口一次聚合，对 7 个 `pageSize=1` 计数请求） | 保留统计接口版本。两套都留会重复「待订正 / 已订正」，且 verdict 出现按次与按题两种互斥口径 |
| 代码块配色（仪表盘强制深色 `#1E293B`，权重高于 `code.css` 的变量写法） | 跟主题走，删除 15 条 `body .code-*` 覆盖 |
| 失败提交面板（直达该次失败复盘的深链，对只回错题列表的链接） | 保留深链 |

另外三处需要人工调和：

- **字体**：仪表盘的 `body { font-family: Inter, ... }` 会盖掉自托管字体栈，而 Inter 既无 `@font-face` 也无外链，实际落到 `system-ui`，因此删除。
- **表格**：≥1024px 保留吸顶表头（`overflow: visible`），表头背景改用主题变量并补 `border-bottom`；<1024px 保留横向滚动、不吸顶。
- **死代码**：移除 `mistakeOverview` 后无引用的 `.mistake-overview*` / `.verdict-bar*` / `.overview-dot*` 样式一并删除。

合并带来的后果，接手时要注意：

- **代码块在浅色模式下变成浅色**（原来任何主题下都是深蓝）。做题页与题解观感随之变化。
- **学生端正文字体变化**：从 `system-ui` 变为自托管 IBM Plex Sans（拉丁）+ 系统中文栈。`docs/W2/evidence/student-v2|v3/` 的 11 张截图不再与当前观感逐像素对应。
- **判题令牌必须 ≥32 位**：`InternalJudgeController` 构造器与 `judge-worker/worker.py` 都会校验，`docker-compose.yml` 未设值直接拒绝启动，`application.yml` 默认值已清空。旧的 `oj-dev-judge-token`（18 位）不再可用。
- **隐藏测试输入上限**从 10,000 字符放宽到 500,000 字符，契约见 `docs/W2/api-contract.md`。

## 四、验证

本轮开发（合并前）：

- 后端单元测试 15 / 15 通过（含新增 2 个）。
- 回归脚本 9 项全过，连续跑两次结果一致。
- 过程中还用过四套临时脚本（图表 13 项、缺口专项 19 项、第一波 22 项、第二波 29 项），全部通过，未入库。
- 明暗双主题、390px 窄屏、三端控制台零报错均已确认。

验证过程中发现并修掉的问题：

1. `setRangeText` 不触发 `input` 事件，会导致高亮和草稿不同步。
2. 部分浏览器对空字符串的 `execCommand('insertText')` 返回成功但不删除选区，改为比对 value 变化后再回退。
3. 捕获 Tab 后键盘用户无法把焦点移出编辑器，补了 Esc。
4. 提交后结果区在内容变高后落到视口外，改为三次滚动。
5. MySQL `only_full_group_by` 报错：SELECT 用 `DATE_FORMAT(...)` 而 GROUP BY 用 `DATE(...)`，改为同一表达式分组。
6. 光标在行首或缩进内部时，Shift+Tab 只删了光标前的空格，改为按整行处理。

合并后（2026-12-12）：

- 后端单元测试 18 / 18 通过，含仪表盘分支带来的 `InternalJudgeControllerTest`、`ProblemCaseValidationTest`。
- 用静态页加无头浏览器核对了 CSS 层叠结果：浅色下代码块为浅色、主按钮蓝底白字、图表轨道为蓝系；深色下点一次开关即生效、刷新保持，主按钮为浅蓝底深字，未出现绿色泄漏；1024 与 390 两档无横向溢出；控制台零报错；无存储值且系统为深色时跟随系统且不写 `localStorage`。
- **整套回归脚本没有在合并后重跑**，需要起栈后执行 `python deploy/verify-student-workspace.py`。

## 五、开发库现状

为了验证图表，造了一批数据，现在开发库里是：

| 项目 | 数量 | 说明 |
|---|---|---|
| 题目 | 23 | 种子 2 道 + 造数 21 道（含 1 道班级题） |
| 知识点 | 10 | 种子 3 个 + 造数 7 个 |
| 账号 | 6 | 种子 4 个 + 新增 student3、student4 |
| 提交 | 53 | 其中 16 条是直接用 SQL 插入的 WA 提交，未走判题 |
| 作业 | 2 | 种子 1 个 + 新增「班级题验证作业」 |

另外有一批提交的时间被用 SQL 整体前移过，用来让折线图跨天。

`docker compose down -v` 会删掉数据卷，下次启动时 Flyway 重跑迁移，回到种子状态（4 个账号、3 个知识点、2 道题、1 个作业、0 条提交）。这一步不可逆，且回归脚本依赖部分造出来的数据，重置后需要重新造数才能再跑。

## 六、已知缺口

- **合并后未跑整套回归**：见第四节。
- **回归脚本的判题断言风险**：`check_submit_and_copy` 断言 `.verdict` 整块在视口内，而仪表盘分支的 `.problem-side` 在 ≥1024px 是内滚动容器，诊断报告很长时可能失败，届时需把断言改成「相对最近滚动容器可见」。
- **规模**：统计接口在几百条提交、上百道错题下的响应时间没有压过。
- **时区**：折线按 UTC 分日，本地凌晨的提交会落到前一天，这个边界没有造数据验证。
- **周期切换**：接口支持 `days` 1–365，前端固定 30，没有做切换控件。
- **班级题动态变化**：只验证了授权学生可见、非本班学生 404，没有验证退班或作业关闭后是否从统计里消失。
- **造数脚本未入库**：`seed_mistakes.py`、`seed_gaps.py` 仍在 `/tmp`，它们会改库，不适合直接进仓库。
- **Playwright 安装步骤未入库**：回归脚本依赖本机已装好 Playwright 与 Chromium，仓库里没有写安装步骤。
- **字体体积的文档表述**：`docs/W2/student-ui.md` 写的是"约 126 KB"，实际是 127,460 字节。
