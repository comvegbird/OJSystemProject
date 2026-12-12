# 学生端 UI 优化变更记录（2026-12-09）

本轮针对学生端做三轮界面优化，基于真实运行截图（1440×900 桌面、390×844 手机）与代码逐行比对定位问题，改后均由 Playwright 实测验证。三轮累计改动两个源文件：`frontend/student/student.css`、`frontend/student/student.js`，外加一处 `frontend/student/mistakes.js`。均为前端改动，经 `docker compose up -d --build backend` 构建进镜像后生效。

五个阶段全部完成：评估 → 第一轮一致性 → 第二轮学习体验 → 第三轮结构与主题 → 全量回归。回归基线对比结果为 `regression_diffs: []`，即第一轮至第三轮所有改动在最终版本中逐项一致、无回退。

## 合并进 `rcf_w2` 后的调整（2026-12-12）

本分支并入 `rcf_w2` 时与该分支上的做题体验、三端深色主题、错题本统计改动做了调和，下面三处与本记录原先的描述不同：

| 项 | 本记录原先 | 合并后 |
| --- | --- | --- |
| 深色模式 | 学生端私有开关，`body.theme-dark` | 统一到共享的 `frontend/shared/theme.js` + `<html data-theme>`，三端一致、跟随系统；本文件的深色规则改写为 `:root[data-theme="dark"]`，`student.js` 的 `applyTheme()` / `ensureThemeToggle()` 删除 |
| 错题概览 | `mistakeOverview()` 三张数字卡 + 错误类型分布条（7 个计数请求） | 改用 `rcf_w2` 的 `GET /api/me/mistakes/stats` 一次聚合：学习概览五卡 + 订正进度条 + 错题类型环形图 + 刷题记录折线 + 知识点条 |
| 代码块 | 始终深色 `#1E293B` | 跟随主题，浅色模式下为浅色，由 `frontend/shared/code.css` 的 `--code-*` 变量驱动 |

正文数字卡、正文字体也随之变化：正文字体改用 `workspace.css` 的自托管字体栈，本目录 `evidence/student-v2|v3/` 的截图不再与当前观感逐像素对应。

## 变更总览

| 轮次 | 主题 | 改动要点 |
| --- | --- | --- |
| 第一轮 | 基础一致性 | 统一链接样式、难度四档配色、吸顶表头、移动端导航 |
| 第二轮 | 学习体验 | 做题页吸顶编辑器、作业进度条、筛选重置、错题概览卡片 |
| 第三轮 | 结构与主题 | CSS token 治理、骨架屏、深色模式、对比度 AA |

## 第一轮：基础一致性

改动集中在 `student.css` 的 V4 覆盖层，不改动原有代码。

| 项 | 变更 | 效果 |
| --- | --- | --- |
| 链接语言 | `table a` 与 `.list > li a` 统一为深色无下划线、悬停变蓝、聚焦恢复下划线 | 修复题库、提交记录、错题本三表与首页卡片的语言冲突；作业标题与课程卡片标题一致 |
| 难度配色 | 入门灰 / 简单蓝 / 中等琥珀 / 困难紫 | 红色从难度语义中移除，只保留给判题失败，消除「困难」与「答案错误」撞色 |
| 吸顶表头 | ≥1024px 下 `thead th` 为 `position: sticky` 并带轻微投影 | 长表格滚动时表头保持可见。需先将 `.table-wrap` 的 `overflow` 置为 `visible`，否则容器会成为 sticky 滚动参照而失效 |
| 移动端导航 | ≤780px 改为 3 列 2 行网格，≤390px 隐藏图标只留文字 | 六个入口在 390px 和 320px 下全部完整可见，触摸高度 44px，取代原先截断第四项的横向条 |

验证：链接 `rgb(23,32,51)` / `none` / 字重 600；表头 `sticky` / `top:0`；390px 与 320px 导航均无横向溢出；五个页面整页无横向溢出。

## 第二轮：学习体验

| 项 | 文件 | 变更 |
| --- | --- | --- |
| 做题页吸顶编辑器 | `student.js`、`student.css` | 右栏加 `problem-side` 类名，≥1024px 下 `position: sticky; top: 24px`，`max-height: calc(100vh - 48px)` 防止结果区撑破视口；编辑器高度改为随视口自适应的 `clamp(18rem, calc(100vh - 28rem), 32rem)` |
| 作业进度条 | `student.js` | `assignmentList()` 复用 `progressLine()`，每项显示进度条与「已通过 x / y 题」；`total=0` 时显示「本作业暂无题目」。该函数为作业页与课程页共用，一处改动两页生效 |
| 筛选重置 | `student.js`、`student.css` | `filtersForm()` 追加「重置」链接，仅当存在有效筛选时显示；用 `<a>` 避免误触发表单。题解页传入保留作业范围的 `resetHref`，避免重置后退化成非作业范围列表 |
| 错题概览卡片 | `mistakes.js`、`student.css` | ~~新增 `mistakeOverview()`：待订正 / 已订正 / 累计三张数字卡，加错误类型分布条（WA/TLE/MLE/RE/CE，可点击跳转筛选）。单接口失败降级为「—」，不影响表格~~ 合并后由 `rcf_w2` 的统计接口概览取代，见文首「合并进 `rcf_w2` 后的调整」 |

吸顶编辑器的实测收益（滚动到页面底部，开关对比）：

| 视口 | 关闭时侧栏顶部 | 开启后 | 收益 |
| --- | --- | --- | --- |
| 1440×900 | -53px | 24px | 77px |
| 1366×768 | -185px | 24px | 209px |
| 1280×720 | -257px | 20px | 277px |
| 1024×700 | -325px | 0px | 325px |

在 1280×720 与 1024×700 下，关闭吸顶滚到底时编辑器仅剩 121px / 53px 可见，开启后标题、语言徽章、提交按钮全部保留。

错题概览的数据语义（合并后）：待订正 / 已订正按题目**最后一次提交**判定；错误类型按**失败提交次数**统计，每次失败提交只归一类，同一道题既有过 WA 又有过 TLE 时会分别计入，因此各类之和等于失败提交数、而不是错题数。接口不可用时列表照常渲染。

## 第三轮：结构与主题

| 项 | 变更 |
| --- | --- |
| CSS token 治理 | 顶部补 LAYERS 分层注释（V1–V5）；`:root` 新增语义 token（背景 / 文字 / 边框 / 阴影）。采用「token 化 + 保留旧规则」策略，未将 641 行压平为单层——压平需改动大量交织的媒体查询，风险大于收益，且与深色模式本质同源，故合并处理 |
| 骨架屏 | `student.js` 新增 `skeleton()`，路由加载态由整块「正在加载…」灰条改为标题条 + 三卡片 + 面板行的占位块，带微光动画；`prefers-reduced-motion` 下关闭动画 |
| 深色模式 | ~~侧栏加「☾/☀ 深浅模式」切换按钮，`body.theme-dark` 覆盖变量并兜底 V1–V4 写死的浅色区域；选择写入 `localStorage`（键 `oj_theme`），刷新后保持，登录页同样跟随~~ 合并后改用共享 `theme.js` 的 `data-theme` 机制，见文首「合并进 `rcf_w2` 后的调整」 |
| 对比度 AA | `.brand small` 由 9px `#94A3B8`（约 2.5:1）用 `--text-faint` 调至 `#53627A`（6.18:1）；`--muted` 由 `#64748B` 调至 `#55657C`（面板上 5.93:1），均达到 WCAG AA |

## 验证方法

- 在 `http://127.0.0.1:8080/ui/` 用 `student1` 登录，桌面 1440×900 与手机 390×844 两种视口。
- 回归基线见 [baseline.json](../../.workbuddy/tmp/ui-audit/baseline.json)，终检见 [final_regression.json](../../.workbuddy/tmp/ui-audit/final_regression.json)，三轮逐项对比无差异。
- 验证脚本与真实截图存于 `.workbuddy/tmp/ui-audit/`：`baseline.py`、`verify_r3full.py`、`final_regression.py`、`seed_mistakes.py`，截图目录 `shots/`、`shots-v4/`、`shots-r2/`、`shots-r3/`、`shots-r3full/`、`shots-final/`。
- 端到端提交正常（题 1 提交 AC）；六个页面 `pageerror` 为空；容器内外 CSS/JS 的 md5 一致，改动确实进入镜像。

## 演示数据与回滚

- 为验证错题概览，用 `student1` 真实提交七份故意写错的代码生成错题，提交编号 #99–#105（题 2/3/4 为 WA，题 5/6 为 RE，题 7 为 CE，题 8 为 TLE）。系统据此形成 7 道待订正 + 1 道已订正。
- 这些错题由提交记录实时计算得出，非独立数据表。如需清除，删除 `submission` 表中 `user_id=1` 且 id 在 99–105 的记录即可，错题会自动消失。
- 改动前的四个前端文件备份在 `.workbuddy/tmp/ui-audit/backup/`（`student.css`、`student.js`、`mistakes.js`、`index.html`）。如需回滚，将备份覆盖回 `frontend/student/` 后重建后端镜像。

## 遗留项（本轮未处理）

- 手机 390px 下表头「错误次数」列因列宽不足竖排为四行，属窄屏表格的固有响应式问题，需单独做表格适配才能根治。
- #99–#105 为演示数据，若用于演示或报告需评估是否保留。

CSS 治理与深色模式的详细取舍、各轮实测数值与截图说明见 [工作日志](../../.workbuddy/memory/2026-12-09.md)。
