CREATE TABLE dashboard_observation (
    teacher_id BIGINT UNSIGNED PRIMARY KEY,
    snapshot_key CHAR(64) NOT NULL,
    advice VARCHAR(600),
    requested_at DATETIME(3) NOT NULL,
    FOREIGN KEY (teacher_id) REFERENCES app_user(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
