CREATE TABLE admin_authority (
    singleton_id TINYINT NOT NULL,
    user_id BIGINT UNSIGNED NOT NULL,
    PRIMARY KEY (singleton_id),
    CONSTRAINT ck_admin_authority_singleton CHECK (singleton_id = 1),
    CONSTRAINT fk_admin_authority_user FOREIGN KEY (user_id) REFERENCES app_user(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

INSERT INTO admin_authority(singleton_id, user_id)
SELECT 1, id FROM app_user
WHERE role = 'ADMIN' AND status = 'ACTIVE'
ORDER BY (username = 'admin') DESC, id
LIMIT 1;
