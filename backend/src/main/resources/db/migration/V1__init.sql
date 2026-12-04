CREATE TABLE app_user (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    username VARCHAR(64) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    display_name VARCHAR(64) NOT NULL,
    role VARCHAR(16) NOT NULL,
    status VARCHAR(16) NOT NULL DEFAULT 'ACTIVE',
    created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    PRIMARY KEY (id),
    UNIQUE KEY uq_app_user_username (username),
    CONSTRAINT ck_app_user_role CHECK (role IN ('STUDENT','TEACHER','ADMIN')),
    CONSTRAINT ck_app_user_status CHECK (status IN ('ACTIVE','DISABLED'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE problem (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    title VARCHAR(200) NOT NULL,
    statement MEDIUMTEXT NOT NULL,
    difficulty INT NOT NULL DEFAULT 1,
    tags JSON NOT NULL,
    visibility VARCHAR(16) NOT NULL DEFAULT 'public',
    time_limit_ms INT NOT NULL DEFAULT 1000,
    memory_limit_kb INT NOT NULL DEFAULT 65536,
    created_by BIGINT UNSIGNED NOT NULL,
    created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    PRIMARY KEY (id),
    KEY idx_problem_visibility (visibility, id),
    CONSTRAINT fk_problem_creator FOREIGN KEY (created_by) REFERENCES app_user(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE test_case (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    problem_id BIGINT UNSIGNED NOT NULL,
    case_no INT NOT NULL,
    input_data MEDIUMTEXT NOT NULL,
    expected_output MEDIUMTEXT NOT NULL,
    is_hidden TINYINT(1) NOT NULL DEFAULT 1,
    explanation TEXT,
    PRIMARY KEY (id),
    UNIQUE KEY uq_test_case_problem_no (problem_id, case_no),
    CONSTRAINT fk_test_case_problem FOREIGN KEY (problem_id) REFERENCES problem(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE submission (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    user_id BIGINT UNSIGNED NOT NULL,
    problem_id BIGINT UNSIGNED NOT NULL,
    assignment_id BIGINT UNSIGNED NULL,
    is_practice TINYINT(1) NOT NULL DEFAULT 1,
    language VARCHAR(16) NOT NULL DEFAULT 'python',
    code MEDIUMTEXT NOT NULL,
    status VARCHAR(16) NOT NULL DEFAULT 'PENDING',
    time_used_ms INT NULL,
    memory_kb INT NULL,
    sample_results JSON NULL,
    error_message TEXT NULL,
    created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    started_at DATETIME(3) NULL,
    finished_at DATETIME(3) NULL,
    updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    PRIMARY KEY (id),
    KEY idx_submission_user (user_id, created_at),
    KEY idx_submission_status (status, id),
    CONSTRAINT fk_submission_user FOREIGN KEY (user_id) REFERENCES app_user(id),
    CONSTRAINT fk_submission_problem FOREIGN KEY (problem_id) REFERENCES problem(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE judge_job (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    submission_id BIGINT UNSIGNED NOT NULL,
    status VARCHAR(16) NOT NULL DEFAULT 'PENDING',
    version BIGINT NOT NULL DEFAULT 0,
    execution_token VARCHAR(64) NULL,
    lease_until DATETIME(3) NULL,
    retry_count INT NOT NULL DEFAULT 0,
    created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    PRIMARY KEY (id),
    UNIQUE KEY uq_judge_job_submission (submission_id),
    CONSTRAINT fk_judge_job_submission FOREIGN KEY (submission_id) REFERENCES submission(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE outbox_event (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    event_id VARCHAR(64) NOT NULL,
    event_type VARCHAR(32) NOT NULL,
    aggregate_id BIGINT UNSIGNED NOT NULL,
    payload JSON NOT NULL,
    status VARCHAR(16) NOT NULL DEFAULT 'PENDING',
    retry_count INT NOT NULL DEFAULT 0,
    next_retry_at DATETIME(3) NOT NULL,
    created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    published_at DATETIME(3) NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uq_outbox_event_id (event_id),
    KEY idx_outbox_pending (status, next_retry_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

INSERT INTO app_user(username, password_hash, display_name, role, status) VALUES
('student1', '$2b$12$J9e9.cvvo9qrSDzTNzhHo.SfhNIEO6B.hojH9w.sVurNrWB5n3L1S', '小林', 'STUDENT', 'ACTIVE'),
('student2', '$2b$12$J9e9.cvvo9qrSDzTNzhHo.SfhNIEO6B.hojH9w.sVurNrWB5n3L1S', '小周', 'STUDENT', 'ACTIVE'),
('teacher1', '$2b$12$J9e9.cvvo9qrSDzTNzhHo.SfhNIEO6B.hojH9w.sVurNrWB5n3L1S', '李老师', 'TEACHER', 'ACTIVE'),
('admin', '$2b$12$J9e9.cvvo9qrSDzTNzhHo.SfhNIEO6B.hojH9w.sVurNrWB5n3L1S', '系统管理员', 'ADMIN', 'ACTIVE');

INSERT INTO problem(title, statement, difficulty, tags, visibility, time_limit_ms, memory_limit_kb, created_by) VALUES
('A+B Problem', '输入两个整数，输出它们的和。', 1, '["基础","数学"]', 'public', 1000, 65536, 3),
('判断奇数', '输入一个整数，若为奇数输出 YES，否则输出 NO。', 1, '["基础","分支"]', 'public', 1000, 65536, 3);

INSERT INTO test_case(problem_id, case_no, input_data, expected_output, is_hidden, explanation) VALUES
(1, 1, '1 2', '3', 0, '样例'),
(1, 2, '-1 1', '0', 1, NULL),
(1, 3, '100 200', '300', 1, NULL),
(2, 1, '3', 'YES', 0, '样例'),
(2, 2, '4', 'NO', 1, NULL);
