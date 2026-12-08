ALTER TABLE submission ADD KEY idx_submission_mistake_timeline (user_id, problem_id, created_at, id);

CREATE TABLE ai_mistake_analysis (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    submission_id BIGINT UNSIGNED NOT NULL,
    input_hash CHAR(64) CHARACTER SET ascii NOT NULL,
    contract_version VARCHAR(16) NOT NULL,
    config_hash CHAR(64) CHARACTER SET ascii NOT NULL,
    state VARCHAR(16) NOT NULL,
    result JSON NULL,
    failure_code VARCHAR(32) NULL,
    lease_token CHAR(36) NULL,
    lease_until DATETIME(3) NULL,
    created_at DATETIME(3) NOT NULL,
    updated_at DATETIME(3) NOT NULL,
    ready_at DATETIME(3) NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uq_ai_analysis_input (submission_id, input_hash, contract_version),
    KEY idx_ai_analysis_queue (state, config_hash, id),
    KEY idx_ai_analysis_lease (state, lease_until),
    CONSTRAINT fk_ai_analysis_submission FOREIGN KEY (submission_id) REFERENCES submission(id),
    CONSTRAINT ck_ai_analysis_state CHECK (state IN ('QUEUED','RUNNING','READY','UNAVAILABLE'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE ai_call_budget (
    scope VARCHAR(16) PRIMARY KEY,
    attempts INT NOT NULL DEFAULT 0
) ENGINE=InnoDB;
INSERT INTO ai_call_budget(scope) VALUES ('real'), ('mock');

CREATE TABLE ai_model_call (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    analysis_id BIGINT UNSIGNED NOT NULL,
    scope VARCHAR(16) NOT NULL,
    provider VARCHAR(32) NOT NULL,
    model VARCHAR(120) NOT NULL,
    input_tokens INT NULL,
    cached_input_tokens INT NULL,
    output_tokens INT NULL,
    duration_ms BIGINT NULL,
    status VARCHAR(32) NOT NULL,
    estimated_usd DECIMAL(14,9) NULL,
    created_at DATETIME(3) NOT NULL,
    PRIMARY KEY (id),
    KEY idx_ai_call_analysis (analysis_id, id),
    CONSTRAINT fk_ai_call_analysis FOREIGN KEY (analysis_id) REFERENCES ai_mistake_analysis(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
