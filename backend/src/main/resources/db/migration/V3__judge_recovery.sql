ALTER TABLE judge_job ADD INDEX idx_judge_job_status_lease (status, lease_until, id);
ALTER TABLE outbox_event ADD COLUMN claim_token VARCHAR(36) NULL AFTER locked_until;
CREATE INDEX idx_outbox_claim_token ON outbox_event (claim_token);
