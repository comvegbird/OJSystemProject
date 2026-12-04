-- ============================================================================
-- OJ 在线评测系统 · 核心库表（第 1 周）
--
-- 负责人：B（数据库与数据逻辑，王浩渤）
-- 版本：V1（2026-12-01）
-- 目标数据库：MySQL 8.0.16+（CHECK 约束从 8.0.16 起生效）
-- 迁移工具：Flyway 命名规范（V1__xxx.sql）；也可用 mysql CLI 直接执行
--
-- 本周范围（对应分工表 B 第 1 周）：
--   用户、题目、测试点、提交四张主表，外加知识点标签两张从表。
--
-- 约定：
--   1. 引擎 InnoDB；字符集 utf8mb4，排序规则 utf8mb4_0900_ai_ci
--      （用户名、标签名等按大小写不敏感比较）。
--   2. 时间统一用 DATETIME(3)，由数据库默认值写入；应用侧不要依赖时区转换。
--   3. 提交记录只追加、不物理删除；状态由评测服务按约定的受控 UPDATE 推进。
--   4. 隐藏测试点与样例测试点同表存储，用 is_sample 区分；
--      面向学生的查询必须只取 is_sample = 1。
--   5. 题目、用户不做物理删除；下架/停用通过状态字段或后续迁移实现。
--   6. 表名 user 在 SQL 中统一加反引号，避免与 MySQL 内置函数混淆。
-- ============================================================================

SET NAMES utf8mb4;

-- ---------------------------------------------------------------------------
-- 表：user（账号）
-- 三种角色共用一张账号表，按 role 展示不同工作区（分工表“三端共用一套账号”）。
-- ---------------------------------------------------------------------------
CREATE TABLE `user` (
    id            BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
    username      VARCHAR(64)     NOT NULL                COMMENT '登录名，全局唯一，大小写不敏感',
    password_hash VARCHAR(255)    NOT NULL                COMMENT '密码哈希（BCrypt，开发种子密码见种子数据说明）',
    display_name  VARCHAR(64)     NOT NULL                COMMENT '展示姓名',
    role          VARCHAR(16)     NOT NULL                COMMENT '角色：STUDENT / TEACHER / ADMIN',
    student_no    VARCHAR(32)     NULL                    COMMENT '学号；教师和管理员为 NULL',
    status        VARCHAR(16)     NOT NULL DEFAULT 'ACTIVE' COMMENT '账号状态：ACTIVE / DISABLED',
    created_at    DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
    updated_at    DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3)
                                  ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
    PRIMARY KEY (id),
    UNIQUE KEY uq_user_username (username),
    UNIQUE KEY uq_user_student_no (student_no),
    CONSTRAINT ck_user_role
        CHECK (role IN ('STUDENT', 'TEACHER', 'ADMIN')),
    CONSTRAINT ck_user_status
        CHECK (status IN ('ACTIVE', 'DISABLED')),
    CONSTRAINT ck_user_username_not_blank
        CHECK (CHAR_LENGTH(TRIM(username)) > 0),
    CONSTRAINT ck_user_display_name_not_blank
        CHECK (CHAR_LENGTH(TRIM(display_name)) > 0)
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4
  COLLATE = utf8mb4_0900_ai_ci
  COMMENT = '账号：学生、教师、管理员共用，按 role 区分工作区';

-- ---------------------------------------------------------------------------
-- 表：problem（题目）
-- ---------------------------------------------------------------------------
CREATE TABLE problem (
    id             BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
    title          VARCHAR(128)    NOT NULL                COMMENT '题目标题',
    statement      MEDIUMTEXT      NOT NULL                COMMENT '题面（Markdown 文本）',
    input_format   MEDIUMTEXT      NOT NULL                COMMENT '输入说明',
    output_format  MEDIUMTEXT      NOT NULL                COMMENT '输出说明',
    difficulty     VARCHAR(16)     NOT NULL                COMMENT '难度：EASY / MEDIUM / HARD',
    time_limit_ms  INT UNSIGNED    NOT NULL DEFAULT 1000   COMMENT '时间限制（毫秒）',
    memory_limit_mb INT UNSIGNED   NOT NULL DEFAULT 256    COMMENT '内存限制（MB）',
    is_published   TINYINT(1)      NOT NULL DEFAULT 0      COMMENT '是否已发布：1 学生可见，0 草稿',
    created_by     BIGINT UNSIGNED NOT NULL                COMMENT '创建教师 user.id',
    created_at     DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
    updated_at     DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3)
                                   ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
    PRIMARY KEY (id),
    KEY idx_problem_published (is_published, id),
    KEY idx_problem_created_by (created_by, id),
    CONSTRAINT fk_problem_created_by
        FOREIGN KEY (created_by) REFERENCES `user` (id) ON DELETE RESTRICT,
    CONSTRAINT ck_problem_title_not_blank
        CHECK (CHAR_LENGTH(TRIM(title)) > 0),
    CONSTRAINT ck_problem_difficulty
        CHECK (difficulty IN ('EASY', 'MEDIUM', 'HARD')),
    CONSTRAINT ck_problem_time_limit
        CHECK (time_limit_ms BETWEEN 100 AND 60000),
    CONSTRAINT ck_problem_memory_limit
        CHECK (memory_limit_mb BETWEEN 16 AND 2048),
    CONSTRAINT ck_problem_published_flag
        CHECK (is_published IN (0, 1))
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4
  COLLATE = utf8mb4_0900_ai_ci
  COMMENT = '题目：由教师创建，草稿与已发布用 is_published 区分';

-- ---------------------------------------------------------------------------
-- 表：tag（知识点标签）
-- 第 3 周“同标签推荐”依赖这张表，第 1 周先随题目一起录入。
-- ---------------------------------------------------------------------------
CREATE TABLE tag (
    id         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
    name       VARCHAR(32)     NOT NULL                COMMENT '标签名，全局唯一',
    created_at DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
    PRIMARY KEY (id),
    UNIQUE KEY uq_tag_name (name),
    CONSTRAINT ck_tag_name_not_blank
        CHECK (CHAR_LENGTH(TRIM(name)) > 0)
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4
  COLLATE = utf8mb4_0900_ai_ci
  COMMENT = '知识点标签：一个题目可挂多个标签';

-- ---------------------------------------------------------------------------
-- 表：problem_tag（题目-标签关系）
-- ---------------------------------------------------------------------------
CREATE TABLE problem_tag (
    problem_id BIGINT UNSIGNED NOT NULL COMMENT '题目 problem.id',
    tag_id     BIGINT UNSIGNED NOT NULL COMMENT '标签 tag.id',
    PRIMARY KEY (problem_id, tag_id),
    KEY idx_problem_tag_tag (tag_id, problem_id),
    CONSTRAINT fk_problem_tag_problem
        FOREIGN KEY (problem_id) REFERENCES problem (id) ON DELETE CASCADE,
    CONSTRAINT fk_problem_tag_tag
        FOREIGN KEY (tag_id) REFERENCES tag (id) ON DELETE CASCADE
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4
  COLLATE = utf8mb4_0900_ai_ci
  COMMENT = '题目与知识点的多对多关系';

-- ---------------------------------------------------------------------------
-- 表：test_case（测试点）
-- 样例与隐藏测试点同表：is_sample = 1 可公开，0 仅教师和评测服务可见。
-- 同一题目的 case_no 唯一，用于稳定排序与逐点回报。
-- ---------------------------------------------------------------------------
CREATE TABLE test_case (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
    problem_id      BIGINT UNSIGNED NOT NULL                COMMENT '所属题目 problem.id',
    case_no         INT UNSIGNED    NOT NULL                COMMENT '题目内序号，从 1 开始',
    input_data      MEDIUMTEXT      NOT NULL                COMMENT '标准输入',
    expected_output MEDIUMTEXT      NOT NULL                COMMENT '期望输出',
    is_sample       TINYINT(1)      NOT NULL DEFAULT 0      COMMENT '是否样例：1 学生可见，0 隐藏',
    created_at      DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
    updated_at      DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3)
                                    ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
    PRIMARY KEY (id),
    UNIQUE KEY uq_test_case_problem_no (problem_id, case_no),
    KEY idx_test_case_problem_sample (problem_id, is_sample, case_no),
    CONSTRAINT fk_test_case_problem
        FOREIGN KEY (problem_id) REFERENCES problem (id) ON DELETE CASCADE,
    CONSTRAINT ck_test_case_no_positive
        CHECK (case_no >= 1),
    CONSTRAINT ck_test_case_sample_flag
        CHECK (is_sample IN (0, 1))
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4
  COLLATE = utf8mb4_0900_ai_ci
  COMMENT = '测试点：样例与隐藏测试点共用，is_sample 区分可见性';

-- ---------------------------------------------------------------------------
-- 表：submission（提交）
-- 一条提交即一次判题任务，id 同时作为对学生展示的“提交编号”，
-- 也是 E 的判题服务回报结果时使用的业务主键。
-- 状态机：
--   QUEUED -> RUNNING -> AC / WA / TLE / MLE / RE / CE
--                      -> SYSTEM_ERROR（评测服务故障，可重试，不计错）
-- 终态（AC/WA/TLE/MLE/RE/CE）不允许被重复或乱序回报覆盖，
-- 更新时必须带状态守卫，见 db/queries/dml_judge_result_update.sql。
-- ---------------------------------------------------------------------------
CREATE TABLE submission (
    id             BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '提交编号（对外展示、判题回报主键）',
    user_id        BIGINT UNSIGNED NOT NULL                COMMENT '提交学生 user.id',
    problem_id     BIGINT UNSIGNED NOT NULL                COMMENT '题目 problem.id',
    language       VARCHAR(16)     NOT NULL                COMMENT '语言：C / CPP / JAVA / PYTHON',
    source_code    MEDIUMTEXT      NOT NULL                COMMENT '源代码全文，一次提交一份，永不覆盖',
    status         VARCHAR(16)     NOT NULL DEFAULT 'QUEUED' COMMENT '状态，见文件头状态机',
    score          INT UNSIGNED    NULL                    COMMENT '得分 0-100；未判定时为 NULL',
    time_used_ms   INT UNSIGNED    NULL                    COMMENT '最大用例耗时（毫秒）',
    memory_used_kb INT UNSIGNED    NULL                    COMMENT '最大用例内存（KB）',
    error_message  TEXT            NULL                    COMMENT '编译/运行错误摘要；仅 CE/RE 等使用',
    submitted_at   DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '提交时间',
    judged_at      DATETIME(3)     NULL                    COMMENT '最后一次判定时间',
    PRIMARY KEY (id),
    KEY idx_submission_user_problem (user_id, problem_id, id),
    KEY idx_submission_problem_status (problem_id, status),
    KEY idx_submission_status (status, id),
    CONSTRAINT fk_submission_user
        FOREIGN KEY (user_id) REFERENCES `user` (id) ON DELETE RESTRICT,
    CONSTRAINT fk_submission_problem
        FOREIGN KEY (problem_id) REFERENCES problem (id) ON DELETE RESTRICT,
    CONSTRAINT ck_submission_language
        CHECK (language IN ('C', 'CPP', 'JAVA', 'PYTHON')),
    CONSTRAINT ck_submission_status
        CHECK (status IN ('QUEUED', 'RUNNING', 'AC', 'WA', 'TLE', 'MLE', 'RE', 'CE', 'SYSTEM_ERROR')),
    CONSTRAINT ck_submission_score
        CHECK (score IS NULL OR score BETWEEN 0 AND 100),
    CONSTRAINT ck_submission_judged_at
        CHECK (
            -- 非法状态交给 ck_submission_status 拒绝，这里只约束已知状态
            status NOT IN ('QUEUED', 'RUNNING', 'AC', 'WA', 'TLE', 'MLE', 'RE', 'CE', 'SYSTEM_ERROR')
            OR
            (status IN ('QUEUED', 'RUNNING') AND judged_at IS NULL)
            OR
            (status IN ('AC', 'WA', 'TLE', 'MLE', 'RE', 'CE', 'SYSTEM_ERROR') AND judged_at IS NOT NULL)
        )
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4
  COLLATE = utf8mb4_0900_ai_ci
  COMMENT = '提交与判题结果：只追加，状态由评测服务受控推进';
