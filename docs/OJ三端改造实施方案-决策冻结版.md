# OJ 三端改造实施方案｜决策冻结版

**评审日期** 2026-12-08  
**开发基线** OJsystem-rcf_w2 工作树 · rcf_w2 · 2d58c0ade9f8d730d5f0326385987d26e7fe7bcd  
**文档状态** 11 项业务决策已冻结。技术契约为评审提案，第 10 节列出的业务边界仍待确认。本轮为静态审查及方案交付。

## 1. 项目现状

### 工作树和证据

| 检查 | 结果 |
| --- | --- |
| 仓库 | D:/Colleage_Work/3_up/software_project/OJsystem-rcf_w2。并列的 OJsystem 是 main（c9d6161c03f10ebc70da5c537d5aba23cdc028d7）。本次以包含三端和 W2/M8 实现的 rcf_w2 为准。 |
| Git 状态 | git status 已通过关闭可选锁的只读调用复核。分支相对于本地缓存的 origin/rcf_w2 跟踪引用领先 3 个提交。开始审查时有 40 个已跟踪修改、1 个已跟踪删除（启动OJ.bat）、0 个暂存差异、492 个未跟踪文件。交付后已跟踪计数一致，未跟踪增至 493，新增项即本方案。 |
| 未提交内容 | 主要落在静态前端、认证和教学契约、后端判题与迁移、部署及证据文件。教师/管理员入口、参考题解、AI、V4–V6 和多份证据等在当前磁盘可读，部分未被 HEAD 包含。后续必须以工作树核对，交付前另审哪些已有文件纳入团队开发基线。 |
| 评审基线 | 两份 2026-12-07 原文已读取，位于 C:/Users/34967/Documents/ChatGPT/软件工程/OJ前端审查-2026-12-07。同目录保留历史核验记录。第 3 节位置均依据当前文件，历史浏览器结果仅用于背景。 |
| 测试现状 | 已核对 Maven、RealStackIT、三个 Playwright 脚本及辅助验收脚本。当前轮次未运行写入型测试，也未把既有证据当成本次实测。 |

### 当前实现

| 层 | 源码事实与关键入口 |
| --- | --- |
| 前端 | 三端 HTML、原生 JS/CSS。WebConfig 将 / 跳到 /ui/，并提供 /ui/teacher/、/ui/admin/ 与 /assets/。学生目录有 index.html、student.js、student.css、mistakes.js，教师及管理员各有 index.html 和端脚本。共享 api.js、staff.js/CSS、code.js/CSS、workspace.css。保留锚点、代码高亮和对比、按用户/题/作业存储的草稿、判题轮询和取消。 |
| 后端 | Java 21、Spring Boot 3.3.5、Maven、Spring Security、MyBatis。controller 包负责认证、题目、教学、提交、题解、AI、管理员及内部判题。service/mapper/entity/dto 分层已存在。JWT Bearer 以 subject 定位账户，JwtAuthenticationFilter 每次读数据库的 ACTIVE 状态和实际角色。AuthController 已有 /api/me 和 /api/auth/me。 |
| API | docs/W2/api-contract.md 与 Controller 联读。响应为 {code,message,data}，null 的 data 可省略，分页为 {items,page,pageSize,total}，时间以 UTC 为业务口径。教学和题解资源在服务端校验班级、题目、作用域和身份。当前 API 差距见第 2、6 节。 |
| 关系库 | docker-compose.yml 配置 MySQL 8.0.46。Flyway 位于 backend/src/main/resources/db/migration。V1 建 app_user、problem、test_case、submission、judge_job、outbox_event，V2 增课程章节、知识点、班级、成员、作业，V3 加判题恢复索引/字段，V4 超管单例，V5 题解和版本，V6 AI 分析与预算。legacy 只用于历史比对。迁移按本地实际最高版本规划，开发前复核冲突和目标实例版本。 |
| 中间件及判题 | Redis 用于提交限流、热状态及进度。MySQL 同一事务建 submission、judge_job、outbox_event；OutboxPublisher 确认 RabbitMQ 路由；Python Worker 通过 jobId 领取，按租约续约、获取测试点、执行 Docker/cgroup 沙箱、回报终态；JudgeService 幂等落库，MongoDB 保存异步诊断并承载已有 AI 文档。Worker 当前仅支持 Python，时间和内存按用例实测最大值汇总。 |
| 部署和测试 | 根 Compose 及 deploy/compose.linux.yml、.env.example 和 docs/W2/deployment-guide.md、m8-linux-deployment.md 为现有入口。backend/pom.xml 有 real-stack 验收配置；RealStackIT 已覆盖教学、账号权限、迁移与事务、Redis 和 Worker/RabbitMQ/MongoDB。deploy/verify-w2-workspaces.py、verify-w2-stage5.py 做 Playwright 业务验收，audit-m8-ui.py 检查布局及截图；另有 verify-w2-reference-solutions.py、verify-w3-mistakes.py、verify-m8-product.py。 |

相对链接以仓库内 docs 目录为基准。[API 契约](W2/api-contract.md) · [判题协议](W2/judge-protocol.md) · [开发交接](../DEVELOPMENT_HANDOFF.md) · [部署入口](W2/deployment-guide.md)

## 2. 11 项冻结决策与实现差距

| 决策 | 冻结规则、现状冲突和模块 | 验收、待确认 |
| --- | --- | --- |
| 01 B · 标签页独立 | shared/api.js 逐次从 localStorage 取共享令牌，学生/员工脚本持有各自显示身份。要求标签页身份独立；退出、切换、401、迟到响应、已挂起表单由会话版本隔离。复用登录、/me、JWT。对应 C01、C09，OJ-01。 | 同浏览器不同角色及同角色不同账号并行，刷新、后退和过期互不影响；旧表单提交在打开时的会话失效后被拒绝。 |
| 02 B · 用例分离 | ProblemService.replaceTestCases 在题目行锁下查提交、删除全部 test_case 并重建。教师维护窗不读隐藏内容却可能提交 []；详情仅返回公开样例和管理者计数。独立样例及隐藏替换路径，元数据独立。对应 D01、B06，OJ-02。 | 只改样例时隐藏行和内容保持原样；已有提交禁止变更参与判题的输入/输出/数量/顺序/资源限制；样例说明可单独保存的推荐规则见第 10 节。 |
| 03 C · 下架与豁免 | ProblemService 可以设 hidden，学生作业过滤隐藏题，再用剩余题数算进度，教师仍按原题集合统计；学生聚合还缺少教师已有的截止时间和题目关联过滤。TeachingService/Mapper、作业 DTO 统一计算。对应 D05、D04，OJ-03。 | 分母固定，区分实际 AC 与豁免，同题只计 1 次；下架保留提交和作业题关联。截止、恢复、全下架、历史异常和重复判定的规则见第 4、10 节。 |
| 04 B · 两个题解作用域 | ReferenceSolutionService 已用 assignment_id 区隔，现仅允许有截止的班级题发布作业题解，作业题解截止前无 AC 解锁路径。增加公开题作业版、同作业正式 AC 提前读、截止统一开放和无截止手动开放。对应 C03，OJ-04。 | 公共与两班两作业分别验证列表和详情；草稿/撤回不可见；检查公共题解提醒；历史排程和题目下架时题解口径待确认。 |
| 05 B · 教师申请、学生授权 | 现有候选和管理视图固定 UNCONFIRMED，发布拒绝所有学生来源。增加针对具体提交的申请、用途/受众展示、匿名/姓名/昵称选择、同意/拒绝/撤销、范围扩大重申、审计。对应 D06，OJ-05。 | 无同意不能发布带学生来源的版本；撤销后列表和直链失效，成绩不变。历史已发布来源处置、署名来源、编辑与再次申请规则见第 10 节。 |
| 06 D · 两类题解 | 保留 TEACHING_COMPARISON（教师审核）与 ACCEPTED_REFERENCE（完整可运行代码及相符 AC）。现有 publish 拒绝通过型，历史 AC 缺冻结配置。沿用版本、RabbitMQ、Worker，判题场景分离。对应 D06、C03，OJ-06。 | 逐字代码与配置匹配；修改代码重新验证；给出真实时间/内存；教师验证不计学生成绩、学情、错题及普通提交统计。 |
| 07 A · 首次分配 | AdminController/AdminService 已有建课并分配教师。班级/课程/作业权限模型继续按单教师链接。对应 D07、B08。 | 既有建课、启用教师选择和课程可见性回归；工作量限于 B08 交互。 |
| 08 B · 班级邀请码 | 现有 TeachingController 支持教师/管理员手动增删成员，class_student 已有组合主键。新增教师生成/停用/重发、学生登录后预览并确认直接入班。对应 D08，OJ-07。 | 旧码立即失效、过期、停用、并发、重复、角色、猜测限流；默认有效期和已移除学生持有效码的行为待确认。 |
| 09 · 取消学生论坛 | 三端和 Controller 中，课程讨论需求通过教师题解库承接。D08 的论坛相关项结案。 | 学生导航、入口和权限验收以题解阅读、授权处理为准。 |
| 10 A · 现有管理员治理 | admin 现有账号/超管、课程首次分配、判题记录和诊断。教学内容由教师处理。D08 治理扩展结案，复用 C04、C05、C06。 | 现有账号管理、超管转让和诊断角色隔离通过回归。 |
| 11 B · 定点 API 扩展 | C08 选题先通用分页再过滤；C06 admin/admin.js 按用户名模糊查前 100 条找自己。推荐沿用 /problems 增场景筛选及新增 /admin/me/capabilities。见 OJ-08、OJ-09。 | page 和 total 同条件，默认题库兼容；管理员打开列表只需一次能力查询，超管转让后重新读取，写操作继续由服务端判断。 |

首轮发布阻断项为 C01 与 D01。C03、D02、D05 及 OJ-03–06 进入核心业务验收。源码复查确认了以上冲突的可达路径。本轮没有触发跨身份写入、用例清空、题解发布或作业下架。

## 3. 原有 32 项问题处理表

位置基于当前工作树。前端路径以 frontend/ 为根，后端类以 backend/src/main/java/com/oj/ 为根。状态为本轮审查判断和后续处理安排。

| ID | 级别 · 改动端 · 状态 | 当前定位 | 有效验收及依赖 |
| --- | --- | --- | --- |
| A01 | P2 · 前端 · 纳入 | shared/staff.css 和 shared/workspace.css 的表格宽度/滚动 | 320–768 px 保留主列和操作，横滚仅在可聚焦表区，次字段可进详情。依赖共用组件。 |
| A02 | P2 · 前端 · 纳入 | student/student.css、shared/code.css、student.js renderProblem | 手机可从题面切编辑/结果，键盘与独立滚动可用，提交反馈可达。依赖 D02、D04。 |
| A03 | P3 · 前端 · 纳入 | student/student.css、shared/staff.css 状态类 | 统一按钮、空态、焦点和正式判定文字，教学及 AI 状态独立。 |
| A04 | P2 · 前端 · 纳入 | shared/staff.js modalForm/openDialog、staff.css 对话框 | 长表单只滚正文，标题和按钮可达，焦点回触发点。依赖 B05、B07。 |
| A05 | P2 · 前端 · 纳入 | student/student.css、shared/code.css、mistakes.js mistakeCode | 手机可在相同位置切换错误/订正，保留原代码、高亮及历史状态。 |
| B01 | P2 · 前端 · 纳入 | student.js renderProblem/renderRecords/renderSubmission、mistakes.js renderMistake | 返回合法站内来源，保留筛选、页码、作业；深链缺来源回语义上级。 |
| B02 | P2 · 前端 · 纳入 | teacher.js 路由末尾、admin.js 路由末尾、student.js render | 未知路径、无权、资源不可用和网络失败有对应动作；原有效锚点可用。 |
| B03 | P2 · 前端 · 纳入 | staff.js modalForm/showSubmission/refreshStaff、teacher.js operateDialog | 断网与 5xx 可重试、中文反馈，业务校验原意保留。依赖 C09。 |
| B04 | P2 · 前端 · 纳入 | student.js renderProblem、shared/code.js 编辑器 | 纯空白提示且不发送，保留输入法、草稿、键盘退出；缩进/复用旧代码渐进验证。 |
| B05 | P2 · 前端 · 纳入 | staff.js openDialog/modalForm/startStaff | 未保存关闭有确认，保存中防重，失败保留填写，成功回焦点；旧身份事件作废。依赖 OJ-01。 |
| B06 | P2 · 前端 · 纳入 | teacher.js testRows/editProblem、ApiDtos.SampleRequest | 样例 10、隐藏 50 组上限反馈，样例说明可编辑，独立保存。依赖 OJ-02。 |
| B07 | P2 · 前端 · 纳入 | teacher.js editAssignment | 候选显示已选，不重复；键盘调整顺序并按 problemIds 顺序回读。依赖 C08。 |
| B08 | P2 · 前端 · 纳入 | admin.js coursesView、AdminController.users/createCourse | 搜索启用教师，姓名和 ID 可核对，仍提交 teacherId，无姓名时显示编号。 |
| B09 | P3 · 前端 · 纳入 | staff.js pager/refreshStaff、student.js pagination/render | 明确首次空态、无匹配、清筛及刷新，单页简化，键盘焦点有落点。 |
| B10 | P2 · 前端 · 纳入 | mistakes.js renderMistake/mistakeAnalysis/renderMistakeReport | 无效错误回最近有效项，GET/POST 错误分开重试，READY 显示 readyAt，禁用 AI 时仍可读可用缓存。 |
| C01 | P0 · 前端 · 首批 | api.js api/clearSession、student.js 登录/init、staff.js startStaff、JwtAuthenticationFilter | 多标签独立，刷新/后退/401 有效；晚响应不改视图，旧写操作不借新令牌。依赖 OJ-01。 |
| C02 | P2 · 前端 · 纳入 | student.js renderCourses/renderAssignments/renderRecords、teacher.js assignmentView | 章节别名或辅助统计失败时主体仍可用，重试失败区块。 |
| C03 | P1 · 共同 · 现契约冲突 | teacher.js publishSolution/solutionView、student.js 题解链接、ReferenceSolutionService.publish/isOpenScope | 分离草稿、发布、开放状态；按班级、作用域及时间控制读取，公共范围提示可达。依赖 OJ-03/04，发布新类型依赖 OJ-05/06。 |
| C04 | P2 · 前端 · 纳入 | admin.js submissionsView、AdminController.submissions | 作业 ID 筛选、清除及分页保留；作业筛选是历史正式提交，全站列表包括练习。 |
| C05 | P2 · 前端 · 纳入 | staff.js showSubmission、SubmissionController.diagnostics | 管理员能看已授权元数据、诊断和刷新，教师仅有授权摘要；诊断不可用时仍见正式判定。 |
| C06 | P2 · 共同 · 契约已批准扩展 | admin.js usersView、AuthController.me、AdminController、UserMapper | 自身权限不依赖用户页；错误仅影响能力区，过期状态无法绕过转让校验。依赖 OJ-09。 |
| C07 | P2 · 前端 · 纳入 | student.js pagination、staff.js pager、ProblemService.pageOffset | 越界跳末页（空集第一页），保留筛选并替换 URL，只补请求一次。 |
| C08 | P2 · 共同 · 契约已批准扩展 | teacher.js relatePoints/editAssignment、ProblemMapper.SEARCH_FILTER | 选题 items/total 服务端同过滤；通用题库兼容；知识点按层读取且局部重试。依赖 OJ-08。 |
| C09 | P2 · 前端 · 随会话修复 | api.js api 解析和错误分支 | 2xx HTML/无包封明确报错，合法无 data 兼容，保留 HTTP/业务码和 Retry-After，无 JSON 的 401 生效。依赖 OJ-01。 |
| D01 | P0 · 共同 · 首批 | teacher.js testRows/editProblem、ProblemService.replaceTestCases、TestCaseMapper | 样例和元数据不会清空隐藏用例；已有提交守卫、显式清空、事务失败回滚。依赖 OJ-02。 |
| D02 | P1 · 前端 · 纳入 | student.js watchSubmission/renderProblem、ApiDtos.SubmissionDto | 校验题号、作业（含 null）及模式，匹配后画结果/请求诊断；路由变更取消；错配可去本人提交详情。 |
| D03 | P2 · 前端 · 纳入 | student.js renderSubmission 的失败分支和轮询、mistakes.js | WA/TLE/MLE/RE/CE 终态进入本次错误复盘；历史无权或不可见有回退。 |
| D04 | P2 · 前端 · 纳入 | teacher.js assignmentView、student.js isClosed/renderProblem、TeachingService.requireStudentAssignment | 分别显示发布和截止状态，跨截止同步日期提示及按钮；409 保留代码，经确认再发课后练习。 |
| D05 | P1 · 共同 · 边界待签 | student.js assignmentProgress、TeachingService.toAssignmentDto/statistics、TeachingMapper 三套统计 | 同一原始题集合，拆实际/豁免/完成，历史保留，服务端是两端进度来源。依赖 OJ-03。 |
| D06 | P2 · 共同 · 衔接新需求 | teacher.js editSolution/openSolution、ReferenceSolutionService candidates/publish/validateSource | 私有引用可预览及明确来源，署名/撤销/证据由 OJ-05、OJ-06 按 P1 验收。 |
| D07 | P3 · 范围结案 · 回归 | admin.js coursesView、AdminController.createCourse、AdminService | 正常首次分配，授权路径和历史权限保持既有机制。对应决策 07。 |
| D08 | P3 · 范围结案及回归 | TeachingController 班级成员接口、AdminController、DEVELOPMENT_HANDOFF.md | 邀请入班进入 OJ-07（P2），回归教师手动成员管理、教师题解库、管理员既有治理。对应决策 08–10。 |

## 4. 新增需求、优先级与实施细则

| 需求 | 优先级、决策及原问题 | 前端 | 后端、数据、API、判题 | 依赖与验收 |
| --- | --- | --- | --- | --- |
| OJ-01 标签页会话 | P0 · 01 · C01/C09 | 三端入口、共享请求、弹窗、轮询 | 复用 login/me 与 JWT。数据库和判题沿用现状。 | 独立登录、刷新、过期、403、后退和并行写请求；T01–T02。 |
| OJ-02 用例独立保存 | P0 · 02 · D01/B06 | 三种保存意图和独立状态 | ProblemController/Service/Mapper、TestCaseMapper、ApiDtos；复用 test_case；样例、隐藏集合 API 和旧端点保护；内部读取顺序需回归。 | 与提交使用同一题目锁；T03–T05。 |
| OJ-03 完成豁免 | P1 · 03 · D05/D04 | 学生作业及首页、教师统计与下架提示 | TeachingService/Mapper/Dtos、ProblemService；豁免事件表；新增进度字段；沿用学生判题写入。 | 与 OJ-04 共用正式 AC 谓词；T06–T07。 |
| OJ-04 题解作用域和开放 | P1 · 04 · C03 | 作业与公共入口、教师开放状态 | ReferenceSolutionController/Service/Mapper、TeachingService；作业开放字段；扩展发布/读取契约；复用正式 AC。 | OJ-03 的资格谓词，学生来源及通过型发布再等 OJ-05/06；T08–T09。 |
| OJ-05 学生授权 | P1 · 05 · D06 | 教师候选和申请、学生授权收件箱 | 授权服务/DTO、题解发布和可见性；授权、审计及版本关联、学生来源代码摘要；无判题变动。 | 依赖 OJ-04 的受众键，和 OJ-06 两道发布门同时生效；T10。 |
| OJ-06 题解代码与 AC 证据 | P1 · 06 · D06/C03 | 题解版本、启动验证和结果 | 验证服务、JudgeService/Mapper/Outbox、Worker 测试配置声明；独立验证及证据、job 目标变更；复用内部 HTTP 与队列。 | 依赖版本、OJ-02 用例保护，并联 OJ-05；T11–T12。 |
| OJ-07 班级邀请码 | P2 · 08 · D08 | 教师生成管理、学生预览/确认 | TeachingService 成员路径、独立邀请码服务、Redis 限流、MySQL 邀请表；无判题改动。 | 依赖 OJ-01，班级权限回归包含 OJ-03/04；T13–T14。 |
| OJ-08 服务端选题分页 | P2 · 11 · C08 | 教师选题接受后端结果 | ProblemController/Service/Mapper 共用仍可入作业的条件；无迁移和判题改动。 | 默认题库契约和 TeachingService 草稿写入均回归；T15。 |
| OJ-09 管理员当前能力 | P2 · 11 · C06 | 管理员独立加载自己能力 | AdminController/AdminService、UserMapper、AdminDtos；使用 admin_authority；无迁移和判题改动。 | 依赖 OJ-01，转让后读新单例；T16。 |
| OJ-10 冻结范围守卫 | P2 · 07/09/10 · D07/D08 | 三端导航和合法既有入口回归 | 课程首次分配、教师题解库、管理员账号权限和诊断复用。 | T17。 |

### OJ-01 · 会话生命周期

- 为每个标签页使用 sessionStorage 持久化一个工作区登录态，内存保留已用 /me 核准的账号、角色、不可变 token、会话代次和 AbortController。登录候选令牌先校验响应角色和 /me，再提交到当前标签页。存储不可用时可退化为本标签页内存，刷新需重登。旧 localStorage 登录态不自动接管，首次升级要求重新登录。按用户/题/作业分区的草稿沿用现有保存机制。
- 每个渲染任务、轮询、写表单和确认弹窗捕获创建时的会话及页面代次。发送前校验两者，统一加捕获的 Bearer；响应返回前、解析后、写 DOM/URL/草稿前再次检查。退出/换号先推进代次，取消 fetch 和定时器，关闭弹窗，清受保护 DOM。已经发出的请求在服务端仍按原令牌执行，客户端取消与丢弃响应不能撤销已提交事务。
- 普通资源 403 保持当前账号并显示资源权限。当前代次的 401 才失效本标签页；旧请求的 401 不能影响新账号。角色入口不匹配时保留有效登录并导向对应角色，需换号才触发登录。对 bfcache，在 pagehide 禁用并隐藏受保护交互、失效当前渲染代次，pageshow 恢复后重新 /me 检查再显示，离线保留登录信息但保持保护区不可操作。
- 新标签页链接用 rel=noopener。浏览器原生「复制标签页」或其他创建方式可能复制初始 sessionStorage，复制后两个标签按独立副本更新，仍可切换到不同账号。验收覆盖共享浏览器上下文和并发登录，服务端无须换 JWT 签发、撤销或引入共享 Cookie 鉴权。

### OJ-02 · 用例保护与并发

- 普通 GET 仅查公开样例和可管理者的隐藏计数；为两种编辑分别给出管理端可比对的版本值。公开样例版本由有序样例行 ID 和含说明的内容生成，隐藏集合版本由有序内部行 ID 生成，响应只给不透明值。普通 GET/PATCH/PUT 响应、错误和日志均不返回隐藏输入、期望输出；内部 Worker 读法独立。
- 样例独立 PUT；隐藏独立 PUT，手工录入完整隐藏集合并确认覆盖，已有非空时清空需显式 confirmClear。在兼容端点 PUT /test-cases 继续接受完整且明确的替换体；现存隐藏集合大于零且请求空数组时返回 409，由新隐藏路径完成授权后的显式清空。旧 DTO 缺 hiddenTestCases 仍 400。灰度时先保护旧接口和加新接口，再上线三个分区的 UI。
- PUT /samples 传完整公开样例和 If-Match；仅修改说明可用原行更新。判题输入、输出、数量及顺序发生变化时先执行已有提交守卫。新增和替换公开行时复用可用样例 case_no，新增长用例分配在当前最大编号之后，保留隐藏行 ID、编号及内容；TestCaseMapper 的 Worker 查询按公开在前、分组内 case_no 顺序读取，普通详情按样例顺序显示，编号无需连续。隐藏替换只删隐藏行并从最大公开编号后分配。没有必须为此迁移的表。
- 题目排它锁覆盖权限、版本、提交数、删除和插入；现有 SubmissionService.create 使用 ProblemMapper.readForSubmission 的 FOR SHARE，先拿到锁的一方确定次序。新增用例/限制变更与教师验证配置共用题目锁，与判题配置代次同事务增加。T05 注入测试事务失败和两条真实连接并发；不用隐藏内容做界面预填测试。

### OJ-03 · 完成豁免的计算与历史

- 发布后的 assignment_problem 是原始题集合，保留 ID、顺序和分母。下架沿用题目 visibility=hidden，影响所有已发布且包含该题的作业；管理界面确认时列出受影响的授权作业和可见计数，窗口内更新题目和豁免必须同事务。发布与下架共用题目锁顺序（多题按 ID）再取得相关作业锁，重查关联和状态，发生并发变化时重试。草稿可删除或替换选中的下架题，恢复可见后可重新选入。
- 统一正式成绩谓词 Q 为同一学生、同一作业、实际关联题目、is_practice=false，且提交时间严格早于有效截止时刻（无截止则按已发布作业的允许区间）。实际完成 = 满足 Q 且至少一次 AC 的题集合大小；豁免 = 截止规则下有效豁免且没有实际 AC 的题集合大小；完成数为两者之和，个人完成率为完成数/原始题目数；班级完成率为当前成员中完成整份作业的成员数/当前成员数。正式提交总次数仍按历史正式记录，UI 显式区分口径。统一聚合以作业题集合为起点并 LEFT JOIN 成员和正式判定，可覆盖零提交及全部下架。
- 推荐正常作业在下架时打开豁免区间，恢复时关闭；有截止作业按截止前最后状态冻结豁免，截止后的下架仅改变可见性。历史 CLOSED 无截止的截止时刻需根据可验证的关闭记录另行确定；缺证据的不补造时间。历史异常清单先只读报告，运行中原已隐藏题可从迁移时点补记，已截止且无证据的隐藏题走经确认的修复。状态异常或零题的历史发布作业用 DATA_REVIEW 和空完成率。
- 建议全部下架且原始题数大于零时个人完成率 100%，实际 AC 仍按 Q，状态显示「已完成（含豁免）」，无成员的班级显示「无学生」，避免将未知进度当成 0%。重复 AC 只计 1，已有 AC 优先于豁免；AC 后的 WA 以及旧 WA 均不抵扣；截止前提交、截止后出 AC 的正式结果计入。保留原记录和历史诊断。学生仍可读其原提交，隐藏题面不返回；教师可读授权的历史正式提交。
- D02 续查先按 problemId 和 assignmentId（含 null）匹配、再展示 isPractice 所代表的正式/课后/自主语义。题面正在等待的刚发提交还必须匹配发起时模式。有合法深链时可回看同作业课后练习记录并显示真实模式。错配停止，保留题面与单独提交详情入口。

### OJ-04 · 题解作用域及开放规则

| 场景 | 建议的服务端读取规则 |
| --- | --- |
| 公共题解 | assignmentId 为空，题目本身公开，教师已发布，且到公共版本排程时间。公共和作业列表均做严格的 null-safe 作用域匹配。 |
| 有截止作业 | 该作业当前班级成员，题属于作业、仍处于合法教学可见范围，且题解发布。当前 UTC 时间达到截止，或该学生按 Q 在该作业同题正式 AC。公开题和班级题同规则。到截止统一开放已发布的作业题解。 |
| 无截止作业 | 上述成员、题目、发布条件均成立，教师通过作业开放操作确定作业范围开放时间。建议该动作作用于此作业全部已发布题解，开放后新发布版本自动可读，教师仍可撤回单份题解。 |
| 资源隔离 | 直接请求详情、列表、筛选及 total 共用可见谓词。未开放的合法列表返回空及 gate 状态，作用域不匹配、班外或不可见详情遵循现行 404。已撤回作品或失效学生授权、失效 AC 证据从列表和详情同时消失。 |

- 共同使用服务端 UTC 与同作业 AC 谓词。现有 assignment 题解的 available_from 被 publish 至少推至截止，迁移时标出 availability 晚于截止的记录；按第 10 节确认如何处理显式延时，现存时间保留可审计。新版本 public 的 availableFrom 继续支持排程，作业版由上述开放规则决定。
- 同一公开题的公共题解可以由学生从公共题库到达。作业界面分别显示两种来源，不把公共题解当成作业解锁；教师选题、作业题解管理及公共题解发布前显示「该题有已发布或已排程的公共题解，学生可从公共题库查看」，仅回传已授权和公开聚合信号，不披露其他教师或班级。若教学要求题解保密，教师可选择已具备班级范围的题，或在其权限内撤回/安排公共题解。

### OJ-05 · 授权、版本和撤销

- 申请绑定申请教师、来源正式 AC 提交、投稿学生、目标 solution、题号、受众（PUBLIC 或具体 assignmentId/classId）、用途、允许使用方式和申请时间。公共版可引用其有权查看的同题正式提交；作业版来源必须是本作业同题。学生通过账号内收件箱查看用途、受众与本人提交预览后，从匿名、真实姓名、平台昵称中明确选择再同意，或拒绝。
- 状态 PENDING → APPROVED / DENIED，APPROVED → REVOKED，未决申请可由教师取消为 CANCELLED。每次变动写不可变事件，附操作者、作用域/用途版本、UTC 时间、请求标识，拒绝和撤销无成绩写入；终态重放相同操作幂等。较高范围或用途/署名改变新建申请，保留被替代申请记录。展示署名用学生同意时确认的快照，匿名永远不返回原作者账号或提交 ID。
- 发布事务先锁题解，再锁所绑定授权，核对提交、目标、受众、用途、当前状态和署名；撤销按同锁序，并撤下引用该授权的已发布版本（或已切换版本仅留历史）。列表和详情对已发布版本同时校验授权关系；用户缓存的后续读取不使用共享缓存。教师按现有课程权限保留私有历史稿，用户端立即停止后续读取，历史版本保留审计，不自动重发。
- 学生来源必须使用结构化来源字段，学生原代码完整字节的同题匹配作为发布守卫，未关联却匹配时返回「请核对来源」并禁止发布。判定输入为后端从提交和版本中重算的 SHA-256；历史摘要分批补录后再开发布。版本界面要求教师申报引用并进行人工审核，包括改写及散落在说明中的代码；仅靠摘要无法识别改写的来源，疑似争议走课程内审核及授权核对。旧草稿可继续私有维护；旧发布若关联提交且无可证明授权，建议上线时撤下待补证。合法教师自编教学版本保留。

### OJ-06 · 教师验证和真实 AC 证据

1. TEACHING_COMPARISON 可含伪代码、推导和片段，经教师发布审核后以教学参考展现。ACCEPTED_REFERENCE 要求完整 Python 代码、不可变版本及真实 AC 证据；优先复用老师有权读取的同题正式 AC。每一新 revision 独立绑定证据。只改文字，代码、语言及配置完全一致时可重绑既有证据；代码或运行配置有差异必须重新判题。
2. 证据键包括 problemId、原始 UTF-8 代码的 SHA-256（按提交给 Worker 的字节，空格和换行参与）、language、运行配置指纹及判题配置代次。指纹覆盖顺序及内容的用例、可见标记、时间/内存限制、输出判定/资源口径、解释器/镜像摘要和执行配置。持久化真实 AC 的来源 ID、完成时间、最大 Time ms/RSS KiB。历史 AC 缺可信的配置绑定、指标或原始字节时排队复判，避免把当前配置冒充历史配置。
3. 专用 solution_verification 与普通 submission 完全分离，共用 judge_job（两个目标字段互斥）、MySQL outbox、现有 RabbitMQ 队列、租约、重试、死信和 Docker Worker。队列保留 jobId/attempt/taskType，验证消息可省略 submissionId，追加 purpose/verificationId；当前 Worker 只依赖 jobId、attempt。Result/start/task 的任务类型由数据库决定。后端先兼容，保证所有后端副本识别任务类型，再打开验证入口；Worker 上报可信执行版本指纹或使用经核验的同质环境，无法建立配置证据的结果不能作为发布资格。
4. 验证创建事务绑定只读代码版本，锁定并记录题目配置代次，同时建设 job 和 outbox；重复创建用幂等键，已有同版本同配置的执行中任务复用。jobData 以题目共享锁确认配置代次并读取测试用例；回报核对执行令牌、任务归属和配置，变更后的有效性标成 STALE。仍运行的旧任务可以结束，结果仅留档。验证终态写验证表，成功时存证据；现有学生任务继续原事务及 Redis/MongoDB 写入。教师只看自己的验证、公开样例进度和聚合诊断。验证永不写学生状态缓存、诊断、课程成绩或 AI 输入，也不作为学生提交、错题和管理员普通提交统计行。
5. 发布、读列表或详情必须查当前仍有效证据。用例、限制、运行版本或输出判定配置变化使旧证据失效，管理端显示「需重新验证」，学生端暂停该通过型版本读取。按 UTC 和同一配置代次比较；历史 revision 与证据均保留。验证资源限额按教师另设额度，使用现有 Redis 不与学生限流键混用。

### OJ-07 至 OJ-09 · 邀请码与定点接口

- **邀请** 每班最多一个当前码。用密码学安全随机数生成 16 位 Crockford Base32 可读码（约 80 位）；规范去分隔和大小写，数据库存带版本的 HMAC-SHA-256（独立服务端密钥），展示原码一次。过期判断由 MySQL 服务端 UTC 时间确定。按学生账号与可信来源网络限流（Redis 原子计数），预览/确认共用预算，失败不返回班级信息，设置 429/Retry-After；Redis 故障时暂停自助入班，手动添加仍按既有机制。原码只进请求体，不进入 URL、日志或长期浏览器存储。
- **确认与撤销** 预览前校验登录学生、码状态，回课程、班级、教师及短时签名 previewToken。确认使用 token 并重查码代次、过期、角色和班级。发码、停用、确认以同一 class_group 行串行；同事务重查当前代次，保留 (class_id, student_id) 主键兜底。普通重试返回已在班，手工入班沿用当前 409 契约。移除仅删关系、保留提交；学生本人可读旧提交，但不再具有班级资源权限。被移除后能否用仍有效码重新加入待确认，推荐教师移除的同时可停用/重发已分发的码，并在 UI 说明。
- **选题** 给 GET /problems 增可选 purpose=assignment-candidate，只给教师/管理员。复用 SEARCH_FILTER，用教师可选「公开或自己的班级题」、管理员可选「公开或班级题」替换该场景的可见谓词，其他筛选保持。search/count 同一谓词、同一读快照，稳定依 created_at DESC,id DESC。创建/改草稿仍由 TeachingService 复判，下架导致候选失效需提示。通用题库省略 purpose 时完全沿用现有条件。
- **管理员** 选择 GET /admin/me/capabilities，因为 AdminController 已统一管理员角色，/me 及别名保持通用登录恢复；新增 AdminDtos.CurrentCapabilities 由 UserMapper 直读单例 admin_authority 是否属于当前主体。只回 {userId,isSuper,canTransferSuper}，能力未知时隐藏敏感入口但用户列表继续可用，转让成功/冲突或刷新时重新获取。后端 AdminService.transferAuthority 继续锁单例并检查真实权限。

## 5. 数据模型与迁移

现有外键按 V1–V6 核实，新增关系标注「拟」。实体名称采用表名。现有 assignment_problem 主键为 (assignment_id, problem_id)，class_student 主键为 (class_id, student_id)。当前 DDL 所示的 submission.assignment_id 没有对应的外键或判题统计复合索引。统计使用显式作业题关联；任何约束收紧前先审异常，并按实际查询计划验证新增索引。

~~~mermaid
erDiagram
    APP_USER ||--o{ COURSE : teaches
    COURSE ||--o{ CLASS_GROUP : has
    CLASS_GROUP ||--o{ CLASS_STUDENT : has
    APP_USER ||--o{ CLASS_STUDENT : joins
    CLASS_GROUP ||--o{ ASSIGNMENT : receives
    ASSIGNMENT ||--o{ ASSIGNMENT_PROBLEM : contains
    PROBLEM ||--o{ ASSIGNMENT_PROBLEM : selected
    PROBLEM ||--o{ TEST_CASE : runs
    APP_USER ||--o{ SUBMISSION : submits
    PROBLEM ||--o{ SUBMISSION : judged
    ASSIGNMENT o|..o{ SUBMISSION : "现有逻辑关联"
    ASSIGNMENT_PROBLEM o|--o{ REFERENCE_SOLUTION : "作业范围可空"
    PROBLEM ||--o{ REFERENCE_SOLUTION : has
    REFERENCE_SOLUTION ||--|{ REFERENCE_SOLUTION_REVISION : versions
    SUBMISSION o|--o{ REFERENCE_SOLUTION_REVISION : source
    ASSIGNMENT_PROBLEM ||--o{ ASSIGNMENT_PROBLEM_EXEMPTION : "拟 历史区间"
    CLASS_GROUP ||--o{ CLASS_INVITE : "拟 换码历史"
    REFERENCE_SOLUTION ||--o{ SOLUTION_CONSENT : "拟 请求"
    SUBMISSION ||--o{ SOLUTION_CONSENT : "拟 代码授权"
    SOLUTION_CONSENT ||--o{ SOLUTION_CONSENT_EVENT : "拟 审计"
    SOLUTION_CONSENT o|--o{ REFERENCE_SOLUTION_REVISION : "拟 使用授权"
    REFERENCE_SOLUTION_REVISION ||--o{ SOLUTION_VERIFICATION : "拟 验证"
    REFERENCE_SOLUTION_REVISION ||--o{ SOLUTION_AC_EVIDENCE : "拟 AC证据"
    SUBMISSION o|--o| JUDGE_JOB : "既有目标 改可空"
    SOLUTION_VERIFICATION o|--o| JUDGE_JOB : "拟 互斥目标"
    SUBMISSION o|--o{ SOLUTION_AC_EVIDENCE : "拟 来源二选一"
    SOLUTION_VERIFICATION o|--o{ SOLUTION_AC_EVIDENCE : "拟 来源二选一"
~~~

下表是设计字段及约束。内部 ID/FK 默认 BIGINT UNSIGNED，时间 DATETIME(3) UTC，状态 VARCHAR(24)，哈希 BINARY(32)，主键 id 默认自增。以下每条历史兼容和回退均保留业务记录。

| 表/扩展 | 字段、主外键、约束与索引 | 生命周期、历史数据与回退 |
| --- | --- | --- |
| test_case · 复用 | 现有 PK id、FK problem_id、UNIQUE (problem_id,case_no)、is_hidden、explanation。无新列。 | 两类写入共用题目锁，独立 ETag。回退关新编辑路由并保留旧写接口防空清保护，已保存数据仍可读取。 |
| assignment_problem_exemption · 拟新增 | id；assignment_id/problem_id 组合 FK；opened_at、ended_at NULL、opened_by 和 ended_by（可空 FK app_user）；reason ENUM('WITHDRAWN','MIGRATION')；active_marker 为 ended_at IS NULL 时 1、其他 NULL 的生成列；UNIQUE (assignment_id,problem_id,active_marker)，INDEX (assignment_id,problem_id,opened_at,ended_at)，INDEX (problem_id,active_marker,assignment_id)。CHECK ended_at >= opened_at 或为空。 | 只增开区间、关闭旧区间，不重写历史。当前已发布题关联直接保留；异常项先报告及标待复核。回退关下架写入及新统计入口，使用兼容版停止继续产生旧口径成绩，已落时间保留待前滚。 |
| assignment · 拟扩展 | solution_opened_at NULL、solution_opened_by NULL FK app_user；可空成对，权限检查由 TeachingService 对班级负责教师执行。 | 无截止作业由教师开通，重复请求返回现有开放时刻。历史 timed 按新读取规则及排程核对，无截止行默认为关闭。回退先隐去新增读路径，保留已开通信息。 |
| solution_consent · 拟新增 | id；solution_id FK；source_submission_id FK；teacher_id、student_id FK app_user；audience ENUM('PUBLIC','ASSIGNMENT')，assignment_id 和 class_id 可空 FK，组合一致性由事务校验；purpose VARCHAR(500)，reuse_mode VARCHAR(24)，status；attribution_mode VARCHAR(16) NULL、attribution_label VARCHAR(128) NULL；requested_at、decided_at、revoked_at、version INT；幂等键 VARCHAR(64)，UNIQUE (teacher_id,request_key)；INDEX (student_id,status,requested_at,id)、INDEX (solution_id,status)、INDEX (source_submission_id,status)。按 solution 行锁保证相同目标与用途最多一条有效未决申请。 | 追加状态事件。匿名快照展示固定标签，可空且不传作者信息。数据回填无法证明授权的标未核准，不产生虚假同意。回退禁用新申请/新发布并继续兑现撤销，保留审计和发布门禁。 |
| solution_consent_event · 拟新增 | id；consent_id FK，actor_id FK app_user；from_status、to_status、occurred_at，request_key VARCHAR(64)，context JSON 仅留用途/范围标识；INDEX (consent_id,occurred_at,id)，UNIQUE (consent_id,request_key)。 | 状态转移与业务写入同事务；历史无审核记为未知，回退保留。学生与教师各读本人的最少所需字段。 |
| reference_solution_revision / submission / problem · 拟扩展 | revision 加 consent_id NULL FK、code_sha256 NULL；submission 加 code_sha256 NULL，INDEX (problem_id,language,code_sha256) 供候选来源核验；按 EXPLAIN 验证统计索引 (assignment_id,user_id,is_practice,problem_id,status,created_at)；另加 judged_config_hash NULL、judged_config_revision BIGINT UNSIGNED NULL；problem 加 judge_config_revision BIGINT UNSIGNED NOT NULL 默认 1。 | 应用写入先兼容空值，摘要分批回填只验证实际代码；缺历史判题版本或环境指纹的提交标旧记录，证据选择器排除。JudgeService 仅在记录到真实 Worker 配置后填 judged_*。回退兼容读取，保留摘要和版本字段。 |
| solution_verification · 拟新增 | id；(solution_id,revision) FK；requested_by FK app_user；problem_id FK；language VARCHAR(16)、code_sha256、config_hash、config_revision BIGINT UNSIGNED；status、time_used_ms INT NULL、memory_kb INT NULL，created_at、finished_at NULL；request_key VARCHAR(64)，UNIQUE (requested_by,request_key)，INDEX (solution_id,revision,config_revision,status)。 | PENDING → RUNNING → 判定终态或 STALE。系统错误需新申请或复用受控重试。回退停新入口、排空任务，留存原始记录。 |
| solution_ac_evidence · 拟新增 | id；(solution_id,revision) FK，problem_id FK；source_submission_id / verification_id 为可空 FK，CHECK 恰有一项；source_status 固定 AC；language、code_sha256、config_hash、config_revision；judged_at、time_used_ms、memory_kb；INDEX (solution_id,revision,config_revision,config_hash) 和来源索引；两条来源分别 UNIQUE (solution_id,revision,source_submission_id) 或 UNIQUE (solution_id,revision,verification_id)。 | 验证结果、版本关联和指标不可变；读写对当前配置重查，旧证据自然失效并可审计。无指标或无可信配置的历史 AC 先复判。旧二进制回退前先安全撤下依赖新证据的公开版本。 |
| judge_job / outbox_event · 拟扩展 | judge_job.submission_id 变可空，增 verification_id NULL FK + UNIQUE。CHECK (submission_id IS NULL) <> (verification_id IS NULL)。保持 attempt/lease 索引。outbox_event schema 不变，以全局 jobId/事件 ID 去重。 | 原学生目标回填无需重建。先发布可双读的后端，兼容未带 purpose 的既有消息；复验延迟消息、租约、幂等。旧二进制前必须停产、排空或由兼容后端收尾验证任务，再切回。 |
| class_invite · 拟新增 | id；class_id FK、created_by/disabled_by FK app_user；code_digest、key_version SMALLINT UNSIGNED、created_at、expires_at、disabled_at NULL，disabled_reason VARCHAR(16) NULL；UNIQUE (key_version,code_digest)，生成列 active_marker 对 disabled_at IS NULL 给 1，UNIQUE (class_id,active_marker)；INDEX (class_id,created_at,id)。 | ACTIVE/EXPIRED 从时间派生，停用/重发关闭旧行；轮换服务端密钥仍能验证未过期老码，主动停用立即生效。回退停发码及确认服务，班级现有成员、历史邀请码保留。 |

授权和验证外键会增加历史删除关联。上线前核对 AdminService/UserMapper 的账号删除和 SubmissionMapper 清理路径：有关联的账号/提交返回现有风格的明确 409，保留必要审计。邀请表的账号 FK 也纳入相关保护。迁移采用新增结构 → 只读差异核对 → 分批可恢复回填 → 确认后启用写入。先在空库与专用 W2 升级库验证，使用 Flyway 新版本文件，不改历史迁移校验和。DDL 回退优先停功能、保留新增表和列，备份恢复只用于隔离验证或在另行批准后按恢复计划执行。

## 6. API 变更评审

下表对外路径均相对于 /api；请求无 body 用「—」。现有 JWT、包封、分页和 400/401/403/404/409/429/503 语义沿用。401 对应无效身份，角色不符 403；按既有资源隐藏政策可返回 404。敏感读取和写入响应使用 no-store；日志脱敏邀请、源代码和隐藏数据。表中错误名称为拟加的可机器判读的 reason 值，数值 code 保持兼容。时间示例 UTC，不改变已有序列化格式；新时间字段输出含 Z。

| 方法与路径 | 参数与请求体 | 成功 data | 认证与校验、错误 | 兼容 · 验收 |
| --- | --- | --- | --- | --- |
| POST /auth/login；GET /me 和 /auth/me（现有） | 登录 {username,password}；GET — | 原 LoginData 或 UserDto | 登录公开，GET Bearer；错误 401，当前账号状态/角色持续读取 | 无服务端契约变化。T01/T02。 |
| GET /problems/{id}（扩展） | id，assignmentId?；— | 原 ProblemDto，管理权下增 samplesVersion、hiddenVersion、judgeConfigLocked。题解影响信号在授权场景可返回 publicSolutionAvailable | 已登录；教学上下文和 canManage 仍由服务端计算；403/404 | 旧 DTO 可忽略新字段，不泄露隐藏原文。T03/T05/T08。 |
| PATCH /problems/{id}（扩展语义） | id；原元数据字段含 visibility? | 原 ProblemDto；下架/恢复服务执行豁免事务 | 出题教师/管理员按现有管理权；限制变更已有提交 409；下架前 UI 显示影响，权限和事务仍由服务端检查 | 字段兼容；详情影响摘要如需显示，可同上加 authorizedAssignmentImpact（授权作业数量和 ID，跨班仅有授权信息）。T03/T05/T06。 |
| PUT /problems/{id}/samples（新增） | id；If-Match: samplesVersion；{samples:[{input,output,explanation?}]} | ProblemDto + 新版本值 | 出题教师/现有管理员题目权限；校验 1–10、长度；400；409 TEST_CONFIG_LOCKED/EDIT_CONFLICT；条件缺少 428 | 新独立端点，兼容旧完整替换。T03–T05。 |
| PUT /problems/{id}/hidden-test-cases（新增） | id；If-Match: hiddenVersion；{hiddenTestCases:[{input,output}],confirmClear?:boolean} | ProblemDto + 新隐藏计数/版本 | 同上；0–50；缺条件 428，400 格式；409 TEST_CONFIG_LOCKED/EDIT_CONFLICT/CONFIRM_CLEAR | 整套隐藏录入，原内容不返回。T04/T05。 |
| PUT /problems/{id}/test-cases（保护扩展） | id；原 {samples,hiddenTestCases} | 原 ProblemDto，兼容新版本值 | 同上；缺隐藏数组 400；会清除既有隐藏时 409 CONFIRM_CLEAR；已有提交 409 | 显式全套替换仍工作，旧客户端清空原有隐藏集需改走独立端点。T04/T05/T17。 |
| GET /assignments；GET /assignments/{id}（扩展） | id 在详情；— | 原 AssignmentDto/数组，增 originalProblemCount、withdrawnItems（题号、顺序和受限状态）、studentProgress?、solutionOpenedAt? | 学生当前班级/教师管理/管理员现行范围；草稿/未授权 403/404 | 保留 problems 和 problemProgress，学生页面迁至 studentProgress。T06/T07。 |
| GET /assignments/{id}/statistics；GET /assignments/{id}/students（扩展） | id；— | 原 statistics 增 actualCompletedStudents、completedStudents、completionRate；成员行附统一进度对象 | 教师班级所有者/管理员；403/404 | acceptedStudents/acceptanceRate 保持现行实际口径；新 UI 明确展示考核完成。T06/T07、T17。 |
| PUT /assignments/{id}/solution-opening（新增） | id；{open:true} | {assignmentId,openedAt} | 任课班级教师；校验已发布、无截止；403/404、409 INVALID_ASSIGNMENT_STATE；重复同操作幂等 | 旧作业接口不变，返回原开放时间。T08/T09。 |
| GET /problems/{id}/solutions/manage；GET /solutions/{id}/revisions（扩展） | id，assignmentId?、page?、pageSize?，详情 revision?；— | 管理 Page/Detail 附 scope/openingState/publicSolutionAvailable、每版 consentState、verificationState、metrics | 对应教师管理权、已发布作业或独立题目管理权；400/403/404/409 | 旧管理字段沿用，新增能力/状态由后端提供。T08–T12。 |
| GET /assignments/{id}/solution-candidates（扩展） | id；problemId、page?、pageSize?；— | 原 Candidate Page，附按目标范围可查的授权摘要，未知用原 UNCONFIRMED | 教师授权作业同题正式 AC，范围/作者匹配；400/403/404 | 原列表不出学生代码。源码预览复用已有 /submissions/{id}。T10/T17。 |
| POST /solutions；PUT /solutions/{id}（扩展） | 原 WriteRequest 及 baseRevision，增 sourceConsentId?、provenanceDeclaration；学生来源继续 sourceSubmissionId | ManagedDetail 附版本、权属、授权/验证状态 | 对应教师；版本冲突 409；作用域、来源及已声明用途校验，400/403/404/409 | 老请求可保存私有稿；发布时新门禁要求来源声明；旧自编已发布版本按迁移核对。T08/T10/T11。 |
| POST /solutions/{id}/publish（扩展） | id；{revision,availableFrom?}，作业版的新开放由作业规则决定 | ManagedDetail；保留原 publishedRevision 等 | 所有者教师；作业和题匹配、版本完整、学生授权和现行 AC 证据；409 CONSENT_REQUIRED/EVIDENCE_REQUIRED/NOT_PUBLISHABLE；403/404 | 教师自编教学型继续使用，作业版时点规则需说明。撤回沿用 DELETE /solutions/{id}。T08–T12。 |
| GET /problems/{id}/solutions；GET /solutions/{id}（扩展） | id，assignmentId?；列表 strategy/tag/page/pageSize；— | 列表原 Page 另增 scope/gate；详情内加署名、验证类型、timeUsedMs/memoryKb（有可读证据时） | 学生，精确作用域、成员、开放、发布、授权和证据状态；合法锁定列表空，详情/班外/错范围 404 | 公共读法、查询和页结构兼容。T08–T12。 |
| POST /solutions/{id}/consents（新增） | id；Idempotency-Key；{submissionId,purpose,audience,reuseMode}，assignmentId/classId 按 solution 推导 | 教师授权申请摘要 {id,status,scope,requestedAt} | 所有者教师，有权读取同题正式 AC；400 格式，403/404 越权，409 处理中或幂等冲突 | 独立资源。T10。 |
| DELETE /solutions/{id}/consents/{consentId}（新增） | id、consentId；— | {id,status:CANCELLED} | 原申请且拥有题解的教师；只可取消 PENDING；403/404/409 | 保留审计记录，相同取消幂等。T10。 |
| GET /me/solution-consents；GET /me/solution-consents/{id}（新增） | 列表 status?、page?、pageSize?；详情 id；— | Page 或本人申请详情（来源提交 ID、用途、班级/范围、作者选项、版本、时点） | 本人学生；本人越界/无资源 404，参数错误 400 | 独立页面；可复用 /submissions/{id} 看本人代码。T10。 |
| PUT /me/solution-consents/{id}/decision（新增） | id；{action:APPROVE或DENY或REVOKE,version,attributionMode?} | {id,status,version,decidedAt,revokedAt?} | 对应学生；非法状态/陈旧版本 409，署名材料无效 400，越权 404 | 重复同一行为幂等；撤销对发布和读取即时生效。T10。 |
| POST /solutions/{id}/revisions/{revision}/verifications（新增） | id、revision、Idempotency-Key；{reuseSubmissionId?} | {verificationId?,status,evidence?,revision}，复用证据时立即 AC，否则排队 | 所有者教师；版本/语言/来源/配置校验；400/403/404/409；额度 429，依赖不可用 503 | 无学生提交副作用；旧来源记录无证据时按任务复判。T11/T12。 |
| GET /solutions/{id}/revisions/{revision}/verifications/{verificationId}（新增） | 三个路径标识；— | {verificationId,status,revision,passedCases?,totalCases?,timeUsedMs?,memoryKb?,evidenceState} | 仅同一授权教师管理者，验证必须属于相同版本；403/404 | 与 /submissions 独立。T11/T12。 |
| POST /classes/{id}/invites（新增） | id；{expiresInSeconds?}，Idempotency-Key；默认及允许范围待确认 | {inviteId,code,expiresAt}，原码仅成功新生成展示 | 班级负责教师；生成及旧码失效原子化；400/403/404/409、429 | 重试同键返回元数据和「已生成」提示，不再次显示原码。T13/T14。 |
| GET /classes/{id}/invites/current（新增） | id；— | {inviteId?,state,expiresAt?,createdAt?} | 班级负责教师；403/404；无当前码 state=NONE | 隐私按最少字段。T13。 |
| DELETE /classes/{id}/invites/{inviteId}（新增） | id、inviteId；— | {inviteId,state:DISABLED} | 班级教师；精准停用指定代次，旧代次不影响新码，404/409 | 同码重复停用幂等。T13。 |
| POST /class-invites/preview（新增） | —；{code} | {course:{id,title},class:{id,name},teacher:{displayName},previewToken,expiresAt} | 登录学生，限流，统一无效码 404；400/403/429/503 | 短时 token 与本人及码代次绑定。T13/T14。 |
| POST /class-invites/join（新增） | —；{previewToken} | {classId,joined}，已加入时 joined=false | 登录学生重验同一班和码，过期/重发 409 INVITE_CHANGED、非法或无权 403/404、429/503 | 教师手工 POST /classes/{id}/students 与 DELETE 路径保留。T13/T14。 |
| GET /problems（扩展） | purpose=assignment-candidate?、keyword、difficulty、tag、page、pageSize；— | 原 ProblemDto Page | 选题场景教师/管理员，未知 purpose 400，错误角色 403 | 省略 purpose 保持通用题库和 API 默认参数。T15。 |
| GET /admin/me/capabilities（新增） | — | {userId,isSuper,canTransferSuper} | 管理员 JWT 加 DB 实时单例，401/403；权威来源不可用按服务端错误处理 | /me、/auth/me、/admin/users 及转让契约兼容。T16。 |

### 内部判题 HTTP 评审

统一要求现有内部凭证，写操作再验本次执行令牌、lease、attempt 和 Job 目标。旧消息仍由旧字段识别，Worker 可按 jobId 驱动五个既有路由。403 表示内部凭证失败，400 参数错误，404 无 Job，409 代次/令牌/配置冲突，5xx 走既有恢复机制。

| 方法与路径（相对 /api） | 参数/体 | 返回和校验 | 兼容与检验 |
| --- | --- | --- | --- |
| POST /internal/judge/jobs/{id}/start | id；{attempt} | {jobId,submissionId?,verificationId?,purpose?,status,executionToken?,leaseSeconds?}。匹配 Job 待领取代次，重复领取无 token。 | 保持学生字段，验证任务独立目标。T12。 |
| GET /internal/judge/jobs/{id} | id；— | 原 task 字段（代码、用例、语言、时/内存限制），按目标选择并提供预期配置指纹/代次，旧配置已变返回 409 且终结验证为 STALE。 | 内部凭证下唯一允许整套隐藏测试读取；普通学生任务保持字段。T03/T12。 |
| POST /internal/judge/jobs/{id}/heartbeat | id；原 {executionToken,passedCases?,totalCases?} | 原成功包封，验证进度写专用记录或以无进度显示 | 保持学生 Redis 路径；验证分支不写学生键。T12。 |
| POST /internal/judge/jobs/{id}/result | id；原判定/指标体，附 workerConfigFingerprint? | 原 {duplicate}，校验路径与 body Job ID、令牌、运行配置和真指标。 | 旧学生结果正常持久化，缺指纹不得作为新证据。T11/T12。 |
| POST /internal/judge/jobs/{id}/retry | id；{executionToken} | 原成功包封，验证与学生按独立目标收尾和重排。 | 重用租约超时和死信；验证不进入学生诊断。T12。 |

样例独立保存请求示例为 If-Match: "samples-opaque"，body 为 {"samples":[{"input":"1 2","output":"3","explanation":"两个输入的和"}]}。学生作业进度可返回 {"originalProblemCount":3,"actualAcceptedCount":1,"exemptedCount":1,"completedCount":2,"completionRate":66.67,"completionState":"IN_PROGRESS"}。班级聚合使用同一进度对象生成，个人和班级的 completionRate 均为 0–100 的数值或无统计对象时为 null；持久化不存百分比。题解通过型返回 {"kind":"ACCEPTED_REFERENCE","verificationState":"VERIFIED","timeUsedMs":18,"memoryKb":10420} 仅用于说明字段结构，数字为契约示例。

## 7. 实施路线与依赖

阶段 2 先统一作业集合、正式 AC 口径及题解读取权限，阶段 3 再将授权和证据纳入发布，避免选错作用域或先发布后补门禁。C06/C08 的契约可在阶段 1 签定后并行实施。邀请码涉及成员可见性，应在作业和题解权限规则明确后联调。六个核心页面可提前画低保真并逐批接真实接口，正式视觉调整等对应业务纵向切片通过。

| 阶段 | 任务和前置依赖 | 交付与完成标准 | 测试及回退 |
| --- | --- | --- | --- |
| 0 · 基线与冻结 | 确认 rcf_w2 本地增量、最高 Flyway 版本；评审 32 项及工作树来源；签署受众、进度、数据/API/判题契约及测试夹具 | 可追溯快照清单、旧新契约映射、批准项和待定项、空库/升级库验收基线 | 只读核验，隔离环境建草稿数据。待定规则由所属阶段单独暂停，独立项可并行。 |
| 1 · 身份和用例 P0 | OJ-01/OJ-02 两组纵向工作；从服务端旧保存保护到前端独立管理；一并处理 C09 | 现有三端正常登录，标签页隔离，隐藏用例保存路径受保护，无新数据库依赖 | T01–T05 与旧录题、判题回归。回退前端时保留服务端清空保护和兼容 PUT，身份有问题时切回上一套已安全的前端版本或暂停受影响入口。 |
| 2 · 下架统计、提交作用域和题解读取 | OJ-03/04、D02、D04，先评审迁移和 Q，再开发列表、详情、权限；先上线教师自编教学版规则 | 两端统计共源；错配不串结果；作业题解的 AC/截止/手动开放跨班隔离 | T06–T09、D02 真实深链、历史样本和截止竞争。回退关闭新上下架写入/开放入口，保留审计数据，题解应收敛至兼容门禁。 |
| 3 · 授权、证据与判题 | OJ-05 与 OJ-06 并行实现，汇合在 publish 事务；先新增表、再灰度验证；依赖阶段 1–2 的锁和作用域 | 学生从收到申请到撤销端到端；通过型证据可重用或复判；学生数据隔离 | T10–T12 真实 Worker 及失败恢复，双版本队列演练。回退时持续兑现撤销、停验证生产并排空，保留历史授权及判题证据。 |
| 4 · 邀请码与定点接口 | OJ-07–09；邀请码与成员变更联调读取权限，选题/能力便于在阶段 1 后前置实施 | 师生邀请码闭环，C08/06 消除客户端推算，兼容原题库和手工入班 | T13–T16。关闭自助入口，保留手工加班和普通题库语义；成员关系、有效码审计一并保留。 |
| 5 · 三端渐进 UI | 原型评审可前置；接入已验收接口，按页面处理其余 P2/P3，淘汰旧占位文案 | 低保真及可点流程走查、六个核心页、五个补充流程，五档屏宽 | Playwright 五档状态/可达性，受保护界面随代次清理。页面按入口回退，保留对应版本的紧急保护。 |
| 6 · 集成、回归与部署 | 所有阶段验收凭据，隔离演练备份恢复、空库和前序迁移升级、升降级顺序 | 三端连续业务验收，兼容性、审计、回滚和真实部署证据齐全 | T01–T17 与第 11 节逐条签收；先关新写入口，按模块保留兼容读、受保护写入及队列收尾。 |

### 正式开发第一批文件

以下为已确认存在的仓库相对路径。新增契约首先补在现有 API 文档，公共或判题协议只有出现实际变化时同步评审。功能开发前须明确测试环境与现有未提交基线。

| 顺序 | 实际路径 | 修改目标、依赖与验收 |
| --- | --- | --- |
| 0 · 契约 | docs/W2/api-contract.md | 签署两类写接口、ETag、旧全量 409、角色与响应包封，核对现有登录契约。前后端和测试共同签收。 |
| 1A · 共享会话 | frontend/shared/api.js | 替换共享登录存储和逐请求读全域令牌；实现标签页会话、代次、取消和严谨错误包封。先做跨标签请求头、401 与迟到响应测试。 |
| 1A · 三端入口及写表单 | frontend/student/student.js、frontend/shared/staff.js、frontend/student/mistakes.js、frontend/teacher/teacher.js、frontend/admin/admin.js | 登录/恢复/退出、bfcache、旧弹窗及写表单、AI/判题轮询挂到 1A 会话。教师和管理员按共享员工入口复用，遍历绕过共享表单的请求调用。T01/T02。 |
| 1B · 用例 API | backend/src/main/java/com/oj/controller/ProblemController.java、backend/src/main/java/com/oj/dto/ApiDtos.java | 加两类独立 PUT 和版本字段，留旧完整契约并保护原隐藏集。依赖契约评审；T03/T04 校验 HTTP 和授权。 |
| 1B · 锁和持久化 | backend/src/main/java/com/oj/service/ProblemService.java、backend/src/main/java/com/oj/mapper/TestCaseMapper.java | 拆读写路径，按类型替换、保留隐藏行、排序并复用已提交保护。依赖已有 ProblemMapper.lockProblem、SubmissionService.create/readForSubmission 共享锁，先用并发测试钉住，已有锁可复用时这两个文件只审；T03–T05。 |
| 1B · 教师界面 | frontend/teacher/teacher.js | 元数据、样例和隐藏替换分三个独立动作；先显示数量、版本、覆盖确认和结果，度过滚动部署时避免发送旧空覆盖。依赖 1A 请求边界和 1B API。T03/T04。 |
| 1A/1B · 现有验收 | deploy/verify-w2-workspaces.py、deploy/verify-w2-stage5.py、backend/src/test/java/com/oj/integration/RealStackIT.java | 同浏览器上下文三端和复用账号切换，双连接竞态、隐藏行比对、旧接口及真实判题回归。测试在专用环境运行。 |

D02 的续查改动紧跟首批，落在 frontend/student/student.js 的 watchSubmission 和 renderProblem，已具备 SubmissionDto 字段。阶段 2 的第一组服务端文件是 TeachingService.java、TeachingMapper.java、TeachingDtos.java、TeachingController.java 和 ProblemService.java，由已批准的豁免迁移一起联调。阶段 3 才动 judge_job、JudgeService 和 Worker。

## 8. 三端低保真原型与交互

沿用 /ui/、/ui/teacher/、/ui/admin/ 和现有锚点。浅色底 #F1F5F3，深绿主操作 #086651，正文 #192925，内容最大约 1160 px，系统字体。桌面主要是 7/5 或 6/6，低于 780 px 默认单列。编辑器保留独立滚动；宽表只在表区滚动；长表单固定标题和主动作，正文滚动。要求焦点可见、键盘可完成选择和长弹窗保存、按钮反馈可读、关键触控目标约 44px，状态带名称。校验 1440、1024、768、390、320 px，无页面横向溢出。以下文字线框给出阅读顺序，不依赖图片、模拟数据或截图。

| 页面/目标 | 桌面与手机低保真结构、主要动作 | API 来源 | 加载/空/错误/权限、验收 |
| --- | --- | --- | --- |
| 学生首页 /ui/#courses · 找到待办 | 桌面「身份和导航」→「左：待完成作业及截止｜右：课程和班级」→「加入班级」。手机依次显示待办、课程班级、加入入口。主动作继续作业或打开课程。 | /courses、/classes、/assignments；进度用 OJ-03 | 各区独立加载；区分未入班和无待办，辅助课名失败仍见作业。只显示本人可读范围。点击进正确作业，进度及截止状态一致。 |
| 学生判题 /ui/#problem/{id} · 完成并核对提交 | 桌面「面包屑/上下文/截止」→「左：题面/限制/样例｜右：编辑器/提交/判定」。手机「题面、编辑、结果」切区，提交区附近显示结果与合法题解入口。 | /problems/{id}?assignmentId=，/assignments/{id}，POST /submissions，/submissions/{id} 及 /diagnostics，题解两种读取入口 | 加载题面与结果分开；空态为尚无提交；草稿、排队、运行、限流、跨截止、诊断丢失与 403/404 均闭环。错配/换会话不画结果，代码可恢复。 |
| AI 错题 /ui/#mistake/{problemId}、#mistakes · 复盘和订正 | 桌面「题目/状态/选定尝试」→「左：原错与 AC 对读｜右：AI 解释/练习建议」；手机先错误选择、代码切换，再报告及练习。主动申请才发分析。 | /me/mistakes、/me/mistakes/knowledge-points、/me/mistakes/{problemId}、/submissions/{id}、GET/POST /me/submissions/{id}/analysis | 历史、分析各自加载，区分未发现错误、尚无报告、推荐为空。无效记录回有效项，429/关闭/5xx 提供相应恢复，报告标 readyAt，本人范围。 |
| 教师首页 /ui/teacher/#courses · 进入教学维护 | 桌面「课程与章节｜班级/作业草稿区」，主动作管理章节、建立已授权教学对象。手机课程在前，班级和作业概览后置。 | /courses、/classes、/assignments、/courses/{id}/chapters；作业统计随详情读取 | 主区先加载，无分配说明后续可做的动作。班级、作业异常独立重试。教师只操作获分配课程。学情无需首页逐作业查询。 |
| 教师题目 /ui/teacher/#problems · 录题和安全编辑 | 桌面筛选、题列表和编辑弹窗，表单顺序「题面限制 → 样例 → 隐藏用例 → 知识点」。手机行显示题名/可见/管理，弹窗正文滚动、固定保存栏。 | /problems、POST/PATCH、PUT /samples、/hidden-test-cases，知识点现行契约 | 分功能加载；首次空题库和筛选空分开。401/403/409 反馈及失败保留表单；canManage 显示可操作，锁题原因就地说明；普通编辑不能发用例保存。 |
| 管理员首页 /ui/admin/#users · 管理用户和权限 | 桌面「导航/身份」→「筛选和新建」→「用户表与行操作」，判题记录和课程分配为顶栏入口。手机把姓名、角色、状态及动作留在行首。 | /admin/users、/admin/me/capabilities、现行账号写接口和转让；/admin/submissions 可按 assignmentId 筛选 | 能力单独加载，错误不遮住用户表，敏感操作等待已授权。区分空结果、分页越界、受保护账号；弱权限和操作冲突由后端校验。 |

### 五个补充交互

| 入口/流程 | 线框行动序列 | 关键状态与连接 |
| --- | --- | --- |
| 教师题解和授权申请 | 作业题或题库 → 分别选作用域 → 候选与已授权代码预览 → 私有版本 → 发申请 → 状态 → 发布 | 作用域、来源、用途和可见范围在发布确认旁。公共题解提醒、未授权/已撤销原因、旧版本、无截止开放动作可见。手机候选和版本上下堆叠。 |
| 学生授权确认 | 学生收件箱（建议新增 #solution-consents）→ 申请详情/本人代码 → 选署名 → 同意或拒绝 → 已同意可撤销 | 加载与空申请分离；确认公开或单班受众及用途，明确对成绩无影响，撤销展示当前可见性后果。跨账号链接无权，处理冲突提示重读。 |
| 教师题解验证 | 版本详情 → 重用同题 AC 候选或启动验证 → 排队/运行 → 真 AC 和指标 → 发布门禁 | 编辑时标识版本，旧任务不更新当前版本；失败或 STALE 可复验。桌面验证做侧栏，手机在版本内容和发布之间，未验证仅标教学型/待验证。 |
| 教师邀请码管理 | #classes/{id} 班级成员区 → 当前状态 → 生成/复制 → 停用或重发 | 生成前显示有效期，重发确认旧码失效。仅首次展示明文；无当前码、过期、冲突有可执行反馈。手机全部操作可达。 |
| 学生加入班级 | 首页加入 → 输入 → 预览课程/班级/任课教师 → 明确确认 → 班级或课程 | 错误码不泄露班级；重复加入进入已有课程，预览后失效回重输。首屏加载、错误重试及角色限制是同一流程的可访问状态。 |

## 9. 六人协作建议

每周结束前用同一份经审查的 API 样例、DDL 草案、版本测试库和角色夹具串联。每个模块由前后端责任人同周交付真实流程，公共契约变更需接口提供者、调用方与验收负责人共同更新代码和用例。

| 责任人 | 主要模块、技术栈及依赖 | 测试责任 | 每周交付 |
| --- | --- | --- | --- |
| 1 · 身份与学生工作区 | 原生 JS、JWT 契约；依赖登录/me、同会话守卫、作业进度和题解 Gate | T01/T02、D02、移动学生流程 | W1 会话/请求/草稿；W2 作业进度、判题续查、题解入口；W3 授权收件箱和邀请码加入；W4 学生宽度和 AI 复盘回归。 |
| 2 · 题库、教学和数据 | Java/MyBatis/Flyway，复用 problem/test_case 和教学表；负责 OJ-02/03/08、Q 和迁移 | T03–T07、T15，空库与升级库 | W1 用例接口与并发；W2 豁免表、两端统计及候选页；W3 核对历史差异和题解读取协作；W4 迁移回退与数据审计。 |
| 3 · 教师端及共享表单 | 原生 JS/CSS，绑定用例、作业、题解、授权、验证、邀请码 API；与 1 共用请求 | 教师关键动作、暂停/重试、移动端、发布 | W1 用例和长表单；W2 学情和选题及开放；W3 候选申请、验证、邀请码交互；W4 教师整链和布局。 |
| 4 · 题解及授权后端 | Java/MyBatis/Flyway，拥有 ReferenceSolution、作用域、授权和读发布职责；依赖 2 的 Q、5 的证据 | T08–T11 的权限、撤销、旧作品回填 | W1 受众、状态及 API 对齐；W2 开放权限和读模型；W3 授权审计及发布联调；W4 历史作品和权限回归。 |
| 5 · 判题与端到端证据 | Java、RabbitMQ、Python/Docker，拥有 job 目标、验证事务、配置版本；依赖 2/4 的题目和版本 | T11/T12，重复投递、租约、混合 Worker、切换回退 | W1 复核协议及真实指标；W2 独立验证与 outbox、Worker 配置握手；W3 真实 Worker 和证据绑定；W4 负载与发布演练。 |
| 6 · 管理员、邀请码后端与集成 | Java/原生 JS、Redis/MySQL、Playwright/Compose；负责权限能力、邀请码服务和发布集成 | T13–T17 与总验收，隔离、报告和回滚 | W1 共享测试环境、能力 API 与管理员接口；W2 发码入班及并发；W3 三端集成与角色/历史回归；W4 发布、部署核对及证据归档。 |

**联调节点** W1 按首批契约跨三端验证身份与用例；W2 以同一作业数据核对两个界面进度、题解 AC/开放和选题 total；W3 把同一 AC 学生提交串到授权、发布、复判、撤销，并把真实邀请码加入后的资源权限测完；W4 验证旧库升级和回退、已有页面、五个宽度，以及三端写入的真实端到端业务。每个节点先核对 API、数据与测试夹具，再进入合并评审。

## 10. 待确认事项及关键风险

| 事项 | 推荐规则与影响 |
| --- | --- |
| 03 截止后的下架和恢复 | 有截止作业以截止前最后豁免状态冻结成绩，截止后管理可见性变化仍记录；未截止恢复即结束豁免。历史 CLOSED 无可靠时间先待核。与「下架即给豁免」的边界需产品确认。 |
| 03 历史异常、全下架与计数 | 截止前创建、晚出 AC 计入；同题多 AC 计一次，WA 不抵扣。有原始题数且全部豁免显示 100% 与「含豁免」，零题异常标待复核；无成员班级显示无统计。缺失历史下架时间不可反推，活动作业可从经确认的迁移时点建立豁免。确认班级完成率继续用当前成员，原提交总次数按历史保留。 |
| 02 已有提交后的说明 | 建议在原 input/output、样例数和顺序逐项相同时允许改说明；这只是展示字段。若课程规则把说明也一起锁定，所有已提交题的该写接口返回 409。 |
| 04 历史排程、无截止范围与下架 | 建议新作业题解按作业整体手动开放；下架时保留题解历史，正常学生访问随题面关闭。历史显式晚于 deadline 的 available_from 记录逐项核对，确认是保留旧排程窗口还是统一迁至新规则。 |
| 05 授权内容和真实姓名来源 | 确认学生同意的范围包括原样引用还是允许整理/改写。若现有 displayName 不能证明真实姓名，建议由学生确认授权时的署名快照，待确认真实姓名来源及其显示政策。同一署名变化或受众扩大重新批准。 |
| 05 撤销与旧作品 | 推荐撤销即撤下仍使用授权的版本，保留审计，教师可合法另发。清理没有可验证来源授权的历史发布作品；已下载、拷贝或浏览器已展示的数据无法追回。确认审计年限及匿名展示。 |
| 06 证据精度、运行环境治理 | Python 和现有指标口径沿用。通过型缺可信配置/时间/内存时复验；建议镜像和判定器由部署版本固定指纹。旧证据评审无法证明相同环境时由教师重判。 |
| 08 邀请有效期、移除后重入 | 推荐默认 7 天，允许课程内配置 1 小时至 30 天，预览 token 5 分钟；确认是否纳入教师移除后的重入限制。若需禁止再入，另定解除方式和保留期，人为移除不清历史。 |
| 开发基线和部署 | 本地未提交内容包含实现和证据。团队须确认纳入的已读文件和现有 Flyway 版本、隔离环境及迁移上线数据抽查。混用只含 HEAD 的后端/API 或旧后端与新验证任务会导致行为不一致。 |

## 11. 测试矩阵与最终验收

实际测试在独立 Compose project 下，用专用容器、数据库、Redis、RabbitMQ vhost/队列环境、MongoDB 和课程/班级/账号种子。RealStackIT 已要求 OJ_IT_DATABASE=/oj_w2_test、OJ_IT_MIGRATION_DATABASE=/oj_w2_migration_test 和 OJ_IT_MONGO=/oj_w2_test（此处为 URL 路径）。复用 deploy/compose.stage6.yml 及 deploy/verify-w2-stage6.sh，按环境核对 URL 再运行后端 mvn test、mvn -Pintegration verify。Playwright 脚本使用当前隔离实例 base URL，并写入独立证据目录；audit-m8-ui.py 读取此实例真实业务 ID。网络/慢响应、旧响应和服务异常可在浏览器或隔离服务注入，判题 AC/WA 和真实指标来自实际 Docker Worker。构造的种子和故障必须在证据中标注。

| 验收 | 方法、夹具与观察点 |
| --- | --- |
| T01 多标签不同身份 | verify-w2-workspaces.py 在同一个 browser.new_context 建学生 A、学生 B、教师、管理员标签，登录和提交测试环境的独立草稿，检查服务端真实主体，开启 noopener、副本标签及同角色互换。 |
| T02 退出/刷新/迟到 | 同上下文用受控延迟使旧 GET/401 迟返，退出、切换、刷新、前进/后退缓存、异角色入口。检查老窗体未发写、轮询停止、其他标签和对应草稿可继续。 |
| T03 样例独立 | RealStackIT + Playwright 校验 GET 管理版本值，2 个隐藏点写入测试夹具，更新公开样例/元数据，核对隐藏原行及实际沙箱判定，列表/响应无隐藏原文。 |
| T04 隐藏保护 | 测试旧空数组、缺字段、显式清空、未授权教师、陈旧 If-Match、事务错误回滚；验证样例独立及隐藏专用路径的保护。 |
| T05 已有提交与并发 | RealStackIT 两事务「取提交共享锁/取题目排它锁」双序；存在待判/失败/AC 的用例和限制写请求为冲突；按批准口径验说明。 |
| T06 下架与豁免 | 初始 3 题、不同状态学生，一次下架、恢复、全下架、跨截止和历史异常；比对分母、实际/豁免计数、两端一致，历史提交仍在。 |
| T07 重复 AC | 同作业同题重复 AC、AC 后 WA、仅 WA、公开题其他作业 AC、课后练习 AC、截止前提交晚出结果，各自按 Q 与原集合聚合。 |
| T08 开放时点 | verify-w2-reference-solutions.py 加两作业和一份无截止作业；测截止前同作业未 AC/AC，截止后，教师主动开通，草稿/撤回/公共题解提示。 |
| T09 隔离 | 同题两班两作业、双角色和已被移除学生，测试列表 total、筛选和直链替换 assignmentId/solutionId，无权限时不泄露题解。 |
| T10 授权 | 发起→学生同意/拒绝→教师发布或拦截→撤销，核对匿名/姓名/昵称、范围扩大重新申请、直链立即失效、并发撤销/发布与审计事件；测试无来源声明的精确重复代码。 |
| T11 证据匹配 | 用真实历史 AC 验一致哈希及配置；修改一个字节、语言/资源、用例或 Worker 配置后失效；复判新版本，验证真实 ms/KiB，拒绝指标缺失或仅历史 AC。 |
| T12 判题隔离 | RealStackIT 加真实 RabbitMQ/Docker，重复投递、租约过期、重试、过期令牌、回报配置变动、滚动切换。对比学生成绩、学情、错题、Redis 学生状态、Mongo 学生诊断和管理员普通统计的前后记录。 |
| T13 邀请码生命周期 | 教师生成、预览、停用、重发、过期边界，验旧码和旧 previewToken 立即失效；429 与降级行为隔离，DB/日志无明文。 |
| T14 邀请和成员 | 批量猜测限流、教师与管理员误用学生请求、其他班级教师管理、并发确认、手工添加与邀请竞态、移除后历史和资源可见性。 |
| T15 选题分页 | 混排公开、自有班级、他人班级和隐藏，叠加难度/关键字筛选，逐页唯一项汇总等于 total、结果可实际入草稿，原通用列表结果比较。 |
| T16 当前管理员能力 | 管理员自己的用户名在百条之后或列表 API 故障，能力独立获取；普通管理员、系统超管、转让后状态、角色停用；直发转让仍被后端授权。 |
| T17 三端回归 | 执行 verify-w2-stage5.py、verify-w2-workspaces.py、audit-m8-ui.py、原题解/错题脚本和 Maven。额外验 D02 错题/作业/模式，设备五宽度、兼容入口和锚点、真实 AC/WA/课后练习、管理员初次分配/诊断、AI 报告与教师题解可读。 |

### 发布签收

- [ ] C01/D01 P0 通过，同源多标签、旧表单、隐藏用例保护和并发测试留有可复查结果。
- [ ] D02/C03/D05 通过，正式提交绑定正确，原分母和豁免两端一致，题解班级与作用域隔离。
- [ ] 学生明确授权、拒绝和撤销生效，发布版本、署名及审计可追溯。
- [ ] 两类题解标识与真实版本 AC 证据、性能数据正确，教师验证从学生链路隔离。
- [ ] 邀请码生成/停用/重发/过期、预览和重复加入均通过，保留手动成员能力。
- [ ] C06/C08 新旧契约兼容，管理员实际授权和页面显示独立。
- [ ] 六个核心界面与五个新增流程通过五档屏宽、键盘、错误和恢复验收。
- [ ] 32 项旧问题分别有解决、合规范围结案或挂起签收记录，引用旧证据的地方保留日期和来源。
- [ ] 隔离环境空库、历史升级、真实判题、依赖故障和回退均有证据；实际验证日志去敏。
- [ ] 产品确认第 10 节的实施规则，再批准进入业务代码改造。

