# M8 三端界面检查清单

修复前使用真实 Chrome 158，在隔离 Docker 项目逐页检查主要路由及已有的业务子页。检查宽度为 1430 px 与 390 px。AI 成品排版取自上一轮真实报告的只读回看。 [页面截图与布局数据](evidence/m8-2026-12-06/before/) · [已缓存的真实报告](evidence/m8-2026-12-06/before/student-cached-real-report.png)

| 编号 | 问题 | 修复与复查目标 |
| --- | --- | --- |
| UI-01 | 学生端使用白色顶栏和深绿，教师及管理员使用深色顶栏和另一套字号、间距与色板。 | 共享色板、表单与导航样式，保留三端原生入口和文案。 |
| UI-02 | 390 px 教师统计表把列名、题名、时间逐字换行，操作列滚出可视区域。滚动表格没有可聚焦入口。 | 保持列的合理宽度，表内横向滚动，提供键盘入口。复查管理员判题表与学生历史。 |
| UI-03 | 学生代码框及教师题解代码为普通文本，代码和判题记录难以扫读。 | 保留原生编辑与草稿语义，增加 Python 高亮。正式判定继续显示文字和缩写。 |
| UI-04 | 错误与订正只并排重印原文，多行修改难定位。 | 按行对齐并标记增删，显示行号。未订正时保留明确的空状态。 |
| UI-05 | 真实报告重复两次知识点标题，原因、验证步骤和证据的层级接近。推荐反馈容易与其他提交混读。 | 按知识点合并摘要和复练方向，突出验证步骤、推荐题和判题反馈。 |
| UI-06 | 教师作业题名紧贴题解链接，版本操作区缺少间隔。部分刷新没有可见加载状态。 | 保持统计口径与版本规则，整理题解操作和表单状态，提供可见的加载、失败和重试反馈。 |

## 修复后证据

| 页面 | 修复前 | 修复后 |
| --- | --- | --- |
| 学生编辑器 | [桌面](evidence/m8-2026-12-06/before/pages/student-editor-desktop.png) | [桌面](evidence/m8-2026-12-06/after/pages/student-editor-desktop.png) · [390 px](evidence/m8-2026-12-06/after/pages/student-editor-narrow.png) |
| 同份真实二分报告、代码差异和反馈 | [原始版本](evidence/m8-2026-12-06/product/student-feedback.png) | [新版](evidence/m8-2026-12-06/after/restart/04-after-restart.png) |
| 教师作业统计 | [390 px](evidence/m8-2026-12-06/before/pages/teacher-statistics-narrow.png) | [390 px](evidence/m8-2026-12-06/after/pages/teacher-statistics-narrow.png) |
| 教师题解管理 | [原始版本](evidence/m8-2026-12-06/product/teacher-solutions.png) | [版本历史](evidence/m8-2026-12-06/after/reference/teacher-version-history.png) |
| 管理员用户与权限 | [桌面](evidence/m8-2026-12-06/before/pages/admin-users-desktop.png) | [桌面](evidence/m8-2026-12-06/after/pages/admin-users-desktop.png) |
| 教师网络故障及学生 AI 重试 | [原始 AI 状态](evidence/ai-mistakes-2026-12-06/mock-final/05-analysis-unavailable.png) | [教师错误重试](evidence/m8-2026-12-06/after/student-regression/teacher-retry.png) · [学生 AI 上游 503](evidence/m8-2026-12-06/after/model-http-503.png) |

Chrome 对照的 17 个主要页面各采集 2 种宽度。更新后 390 px 的教师完成度表完整显示，提交宽表仍可在聚焦区域内滚动。学生用原生文本框提交，Python 关键字和字符串高亮可与输入和草稿一致回读。长代码改用原文显示，避免大量生成高亮节点。报告用真实数据断言一个知识点只出现一个区块。验收期间发现重排后的摘要节点一度被转成对象文本，已修复并用同份缓存报告复核。 [桌面和窄屏证据](evidence/m8-2026-12-06/after/layout.log) · [轮询、草稿与重试](evidence/m8-2026-12-06/after/student-regression.log)

## M8 之后的界面改动

上面的 M8 清单与证据保持原样，以下是之后的改动。

| 编号 | 问题 | 处理 |
| --- | --- | --- |
| UI-07 | 学生编辑器按 Tab 会跳出文本框，高亮每次输入全量重绘。 | 增加 Tab / Shift + Tab 缩进（支持多行选区）与 Esc 退出焦点，高亮按帧合并。 |
| UI-08 | 提交后结果区在窄屏或内容变高后落到视口外。 | 提交成功、判题终态、诊断渲染各滚动一次结果区。 |
| UI-09 | 代码只能手动选中复制。 | 题解、提交详情、错题本原文增加“复制代码”按钮；行差异视图不加，避免带出行号。 |
| UI-10 | 390 px 下学生端表格压缩列，表头逐字换行。 | 表格最小宽度提到 34rem，表头保持单行，在可聚焦表区内横向滚动。 |
| UI-11 | 失败提交详情仍写“分析与推荐将在后续迭代开放”。 | 改为进入该题错题复盘的入口。 |
| UI-12 | 三端只有浅色主题和系统字体。 | 色板变量化并新增深色主题，顶栏开关 + 跟随系统；自托管 OFL 字体。 |
| UI-13 | 学生登录页暴露教师端与管理员端入口。 | 学生登录页移除角色入口，教师端与管理员端保持不变。 |

这些改动在本地 Compose 全栈上用 Playwright + Chromium 回归：学生端 22 项、明暗双主题与三端 29 项，全部通过。回归脚本已合并为 [verify-student-workspace.py](../../deploy/verify-student-workspace.py)，断言对着接口计算，不依赖固定数据量。
