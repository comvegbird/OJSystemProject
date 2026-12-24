CREATE INDEX idx_submission_assignment_stats
    ON submission (assignment_id, is_practice, user_id, problem_id, status, created_at);

CREATE INDEX idx_submission_created_id
    ON submission (created_at, id);
