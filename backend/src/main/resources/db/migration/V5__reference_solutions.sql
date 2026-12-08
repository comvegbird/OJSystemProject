CREATE TABLE reference_solution (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    problem_id BIGINT UNSIGNED NOT NULL,
    owner_teacher_id BIGINT UNSIGNED NOT NULL,
    assignment_id BIGINT UNSIGNED NULL,
    state VARCHAR(16) NOT NULL DEFAULT 'DRAFT',
    latest_revision INT NOT NULL DEFAULT 1,
    published_revision_id INT NULL,
    available_from DATETIME(3) NULL,
    published_at DATETIME(3) NULL,
    PRIMARY KEY (id),
    KEY idx_solution_visibility (problem_id, state, available_from, id),
    KEY idx_solution_assignment (assignment_id, problem_id, state),
    KEY idx_solution_owner (owner_teacher_id, problem_id, assignment_id, id),
    CONSTRAINT fk_solution_problem FOREIGN KEY (problem_id) REFERENCES problem(id),
    CONSTRAINT fk_solution_owner FOREIGN KEY (owner_teacher_id) REFERENCES app_user(id),
    CONSTRAINT fk_solution_assignment_problem FOREIGN KEY (assignment_id, problem_id)
        REFERENCES assignment_problem(assignment_id, problem_id),
    CONSTRAINT ck_solution_state CHECK (state IN ('DRAFT','PUBLISHED','WITHDRAWN')),
    CONSTRAINT ck_solution_publication CHECK (
        (published_revision_id IS NULL AND available_from IS NULL AND published_at IS NULL AND state IN ('DRAFT','WITHDRAWN'))
        OR (published_revision_id IS NOT NULL AND available_from IS NOT NULL AND published_at IS NOT NULL
            AND state IN ('PUBLISHED','WITHDRAWN'))
    )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE reference_solution_revision (
    solution_id BIGINT UNSIGNED NOT NULL,
    revision INT NOT NULL,
    kind VARCHAR(24) NOT NULL,
    title VARCHAR(200) NOT NULL,
    strategy VARCHAR(100) NOT NULL,
    approach TEXT NOT NULL,
    time_complexity VARCHAR(240) NOT NULL,
    space_complexity VARCHAR(240) NOT NULL,
    language VARCHAR(32) NOT NULL,
    reference_code MEDIUMTEXT NOT NULL,
    teacher_comment TEXT NULL,
    source_submission_id BIGINT UNSIGNED NULL,
    created_at DATETIME(3) NOT NULL,
    PRIMARY KEY (solution_id, revision),
    CONSTRAINT fk_solution_revision FOREIGN KEY (solution_id) REFERENCES reference_solution(id),
    CONSTRAINT fk_solution_source FOREIGN KEY (source_submission_id) REFERENCES submission(id),
    CONSTRAINT ck_solution_kind CHECK (kind IN ('ACCEPTED_REFERENCE','TEACHING_COMPARISON'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

ALTER TABLE reference_solution ADD CONSTRAINT fk_solution_published_revision
    FOREIGN KEY (id, published_revision_id) REFERENCES reference_solution_revision(solution_id, revision);

CREATE TABLE reference_solution_tag (
    solution_id BIGINT UNSIGNED NOT NULL,
    revision INT NOT NULL,
    tag VARCHAR(48) COLLATE utf8mb4_0900_bin NOT NULL,
    PRIMARY KEY (solution_id, revision, tag),
    CONSTRAINT fk_solution_tag_revision FOREIGN KEY (solution_id, revision)
        REFERENCES reference_solution_revision(solution_id, revision)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
