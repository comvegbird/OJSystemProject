CREATE TABLE class_showcase (
    submission_id BIGINT UNSIGNED PRIMARY KEY,
    explanation VARCHAR(1500) NOT NULL,
    state VARCHAR(16) NOT NULL,
    created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    reviewed_at DATETIME(3) NULL,
    CONSTRAINT fk_showcase_submission FOREIGN KEY (submission_id) REFERENCES submission(id),
    CONSTRAINT ck_showcase_state CHECK (state IN ('PENDING','APPROVED','DECLINED','WITHDRAWN'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE teaching_review (
    assignment_id BIGINT UNSIGNED NOT NULL,
    problem_id BIGINT UNSIGNED NOT NULL,
    fingerprint CHAR(64) NOT NULL,
    content JSON NULL,
    requested_at DATETIME(3) NOT NULL,
    PRIMARY KEY (assignment_id,problem_id),
    CONSTRAINT fk_review_problem FOREIGN KEY (assignment_id,problem_id)
        REFERENCES assignment_problem(assignment_id,problem_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
