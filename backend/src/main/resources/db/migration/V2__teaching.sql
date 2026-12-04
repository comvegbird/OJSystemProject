CREATE TABLE course (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    code VARCHAR(64) NOT NULL,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    teacher_id BIGINT UNSIGNED NOT NULL,
    created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    PRIMARY KEY (id),
    UNIQUE KEY uq_course_code (code),
    KEY idx_course_teacher (teacher_id),
    CONSTRAINT fk_course_teacher FOREIGN KEY (teacher_id) REFERENCES app_user(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE chapter (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    course_id BIGINT UNSIGNED NOT NULL,
    title VARCHAR(200) NOT NULL,
    sort_order INT NOT NULL DEFAULT 0,
    created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    PRIMARY KEY (id),
    KEY idx_chapter_course (course_id, sort_order),
    CONSTRAINT fk_chapter_course FOREIGN KEY (course_id) REFERENCES course(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE knowledge_point (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    chapter_id BIGINT UNSIGNED NOT NULL,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    PRIMARY KEY (id),
    KEY idx_knowledge_chapter (chapter_id),
    CONSTRAINT fk_knowledge_chapter FOREIGN KEY (chapter_id) REFERENCES chapter(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE problem_knowledge_point (
    problem_id BIGINT UNSIGNED NOT NULL,
    knowledge_point_id BIGINT UNSIGNED NOT NULL,
    PRIMARY KEY (problem_id, knowledge_point_id),
    KEY idx_pkp_knowledge (knowledge_point_id, problem_id),
    CONSTRAINT fk_pkp_problem FOREIGN KEY (problem_id) REFERENCES problem(id) ON DELETE CASCADE,
    CONSTRAINT fk_pkp_knowledge FOREIGN KEY (knowledge_point_id) REFERENCES knowledge_point(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE class_group (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    course_id BIGINT UNSIGNED NOT NULL,
    name VARCHAR(128) NOT NULL,
    teacher_id BIGINT UNSIGNED NOT NULL,
    created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    PRIMARY KEY (id),
    UNIQUE KEY uq_class_course_name (course_id, name),
    CONSTRAINT fk_class_course FOREIGN KEY (course_id) REFERENCES course(id),
    CONSTRAINT fk_class_teacher FOREIGN KEY (teacher_id) REFERENCES app_user(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE class_student (
    class_id BIGINT UNSIGNED NOT NULL,
    student_id BIGINT UNSIGNED NOT NULL,
    created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    PRIMARY KEY (class_id, student_id),
    KEY idx_class_student_student (student_id, class_id),
    CONSTRAINT fk_class_student_class FOREIGN KEY (class_id) REFERENCES class_group(id) ON DELETE CASCADE,
    CONSTRAINT fk_class_student_user FOREIGN KEY (student_id) REFERENCES app_user(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE assignment (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    class_id BIGINT UNSIGNED NOT NULL,
    chapter_id BIGINT UNSIGNED NULL,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    status VARCHAR(16) NOT NULL DEFAULT 'DRAFT',
    deadline DATETIME(3) NULL,
    created_by BIGINT UNSIGNED NOT NULL,
    created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    PRIMARY KEY (id),
    KEY idx_assignment_class (class_id, status),
    CONSTRAINT fk_assignment_class FOREIGN KEY (class_id) REFERENCES class_group(id),
    CONSTRAINT fk_assignment_chapter FOREIGN KEY (chapter_id) REFERENCES chapter(id),
    CONSTRAINT fk_assignment_creator FOREIGN KEY (created_by) REFERENCES app_user(id),
    CONSTRAINT ck_assignment_status CHECK (status IN ('DRAFT','PUBLISHED','CLOSED'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE assignment_problem (
    assignment_id BIGINT UNSIGNED NOT NULL,
    problem_id BIGINT UNSIGNED NOT NULL,
    sort_order INT NOT NULL DEFAULT 0,
    PRIMARY KEY (assignment_id, problem_id),
    KEY idx_assignment_problem_problem (problem_id),
    CONSTRAINT fk_ap_assignment FOREIGN KEY (assignment_id) REFERENCES assignment(id) ON DELETE CASCADE,
    CONSTRAINT fk_ap_problem FOREIGN KEY (problem_id) REFERENCES problem(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

ALTER TABLE outbox_event ADD COLUMN locked_until DATETIME(3) NULL AFTER status;

INSERT INTO course(code, title, description, teacher_id) VALUES
('ALGO-2026', '算法设计与分析', '动态规划、图论与算法设计课程', 3);

INSERT INTO chapter(course_id, title, sort_order) VALUES
(1, '动态规划基础', 1),
(1, '图论基础', 2);

INSERT INTO knowledge_point(chapter_id, title, description) VALUES
(1, '最优子结构', '动态规划基本性质'),
(1, '状态转移', '状态定义与转移方程'),
(2, '最短路径', '图论基础算法');

INSERT INTO class_group(course_id, name, teacher_id) VALUES
(1, '计算机 1 班', 3);

INSERT INTO class_student(class_id, student_id) VALUES
(1, 1),
(1, 2);

INSERT INTO problem_knowledge_point(problem_id, knowledge_point_id) VALUES
(1, 1),
(2, 2);

INSERT INTO assignment(class_id, chapter_id, title, description, status, deadline, created_by) VALUES
(1, 1, '动态规划第一次作业', '完成两道基础练习题', 'PUBLISHED', DATE_ADD(NOW(3), INTERVAL 7 DAY), 3);

INSERT INTO assignment_problem(assignment_id, problem_id, sort_order) VALUES
(1, 1, 1),
(1, 2, 2);
