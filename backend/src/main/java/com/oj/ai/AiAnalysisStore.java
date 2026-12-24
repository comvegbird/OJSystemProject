package com.oj.ai;

import com.oj.service.AuthService.ApiException;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Repository;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.UUID;

@Repository
public class AiAnalysisStore {
    private final JdbcClient db;

    public AiAnalysisStore(JdbcClient db) {
        this.db = db;
    }

    record Job(long id, long submissionId, String inputHash, String state, String result,
               String failureCode, String leaseToken, LocalDateTime updatedAt, LocalDateTime readyAt) {}

    private static final String JOB_COLUMNS = """
            SELECT id, submission_id, input_hash, state, result, failure_code, lease_token, updated_at, ready_at
            FROM ai_mistake_analysis
            """;

    Job latest(long submissionId, String version) {
        return db.sql(JOB_COLUMNS + """
                WHERE submission_id = :submission AND contract_version = :version
                ORDER BY updated_at DESC, id DESC LIMIT 1
                """).param("submission", submissionId).param("version", version).query(Job.class).optional().orElse(null);
    }

    private Job byInput(long submissionId, String hash, String version) {
        return db.sql(JOB_COLUMNS + " WHERE submission_id = :submission AND input_hash = :hash AND contract_version = :version")
                .param("submission", submissionId).param("hash", hash).param("version", version)
                .query(Job.class).optional().orElse(null);
    }

    @Transactional
    public Job enqueue(long userId, long submissionId, String hash, String version, String configHash) {
        db.sql("SELECT id FROM app_user WHERE id = :user FOR UPDATE").param("user", userId).query(Long.class).single();
        // 持有用户行锁时先去重再限流，避免同一学生的并发请求重复入队或绕过频率限制。
        Job existing = byInput(submissionId, hash, version);
        if (existing != null && !"UNAVAILABLE".equals(existing.state())) return existing;
        Job latest = latest(submissionId, version);
        if (latest != null && ("QUEUED".equals(latest.state()) || "RUNNING".equals(latest.state()))) return latest;
        long recent = db.sql("""
                SELECT COUNT(*) FROM ai_mistake_analysis a JOIN submission s ON s.id = a.submission_id
                WHERE s.user_id = :user AND a.created_at > UTC_TIMESTAMP(3) - INTERVAL 1 MINUTE
                """).param("user", userId).query(Long.class).single();
        if (recent >= 3) throw new AiRateLimitException();
        // 只有 UNAVAILABLE 任务会走到这里，冷却期结束后复用原记录重试。
        if (existing != null) {
            int requeued = db.sql("""
                    UPDATE ai_mistake_analysis SET state = 'QUEUED', failure_code = NULL,
                        created_at = UTC_TIMESTAMP(3), updated_at = UTC_TIMESTAMP(3)
                    WHERE id = :id AND state = 'UNAVAILABLE' AND updated_at <= UTC_TIMESTAMP(3) - INTERVAL 15 SECOND
                    """).param("id", existing.id()).update();
            if (requeued == 0) throw new AiRateLimitException();
        } else {
            db.sql("""
                    INSERT INTO ai_mistake_analysis(submission_id,input_hash,contract_version,config_hash,state,created_at,updated_at)
                    VALUES (:submission,:hash,:version,:config,'QUEUED',UTC_TIMESTAMP(3),UTC_TIMESTAMP(3))
                    """).param("submission", submissionId).param("hash", hash).param("version", version)
                    .param("config", configHash).update();
        }
        return byInput(submissionId, hash, version);
    }

    @Transactional
    public Job claim(String configHash, String version, long leaseSeconds) {
        Job job = db.sql(JOB_COLUMNS + """
                WHERE state = 'QUEUED' AND config_hash = :config AND contract_version = :version
                ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED
                """).param("config", configHash).param("version", version).query(Job.class).optional().orElse(null);
        if (job == null) return null;
        String token = UUID.randomUUID().toString();
        db.sql("""
                UPDATE ai_mistake_analysis SET state = 'RUNNING', lease_token = :token,
                    lease_until = TIMESTAMPADD(SECOND,:seconds,UTC_TIMESTAMP(3)), updated_at = UTC_TIMESTAMP(3)
                WHERE id = :id
                """).param("token", token).param("seconds", leaseSeconds).param("id", job.id()).update();
        return new Job(job.id(), job.submissionId(), job.inputHash(), "RUNNING", null, null, token, job.updatedAt(), null);
    }

    void expire(String configHash, String version) {
        db.sql("""
                UPDATE ai_mistake_analysis SET state = 'UNAVAILABLE', failure_code = 'INTERRUPTED',
                    lease_token = NULL, lease_until = NULL, updated_at = UTC_TIMESTAMP(3)
                WHERE (state = 'RUNNING' AND lease_until < UTC_TIMESTAMP(3))
                   OR (state = 'QUEUED' AND (config_hash <> :config OR contract_version <> :version)
                       AND created_at < UTC_TIMESTAMP(3) - INTERVAL 3 MINUTE)
                """).param("config", configHash).param("version", version).update();
    }

    // 仅当前持有租约的执行者可以回写，防止超时任务的迟到结果覆盖重试结果。
    void finish(Job job, String result, String failureCode) {
        db.sql("""
                UPDATE ai_mistake_analysis SET state = :state, result = :result, failure_code = :failure,
                    lease_token = NULL, lease_until = NULL, updated_at = UTC_TIMESTAMP(3),
                    ready_at = CASE WHEN :state = 'READY' THEN UTC_TIMESTAMP(3) END
                WHERE id = :id AND state = 'RUNNING' AND lease_token = :token
                """).param("state", result == null ? "UNAVAILABLE" : "READY").param("result", result)
                .param("failure", failureCode).param("id", job.id()).param("token", job.leaseToken()).update();
    }

    int studentUsedCalls(long userId, AiProperties properties) {
        return db.sql("SELECT attempts FROM ai_call_budget WHERE scope = :scope")
                .param("scope", properties.studentScope(userId))
                .query(Integer.class).optional().orElse(0);
    }

    @Transactional
    public Long reserveCall(Job job, long userId, AiProperties properties) {
        String budgetScope = properties.studentScope(userId);
        db.sql("INSERT IGNORE INTO ai_call_budget(scope, attempts) VALUES (:scope, 0)")
                .param("scope", budgetScope).update();
        int updated = db.sql("""
                UPDATE ai_call_budget SET attempts = attempts + 1 WHERE scope = :scope AND attempts < :limit
                """).param("scope", budgetScope).param("limit", properties.studentQuota()).update();
        if (updated == 0) return null;
        var key = new org.springframework.jdbc.support.GeneratedKeyHolder();
        db.sql("""
                INSERT INTO ai_model_call(analysis_id,scope,provider,model,status,created_at)
                VALUES (:analysis,:scope,:provider,:model,'STARTED',UTC_TIMESTAMP(3))
                """).param("analysis", job.id()).param("scope", properties.scope()).param("provider", properties.provider())
                .param("model", properties.model()).update(key, "id");
        return java.util.Objects.requireNonNull(key.getKey(), "AI call audit ID missing").longValue();
    }

    void recordCall(long id, ModelClient.Usage usage, long elapsed, String status, BigDecimal estimatedUsd) {
        db.sql("""
                UPDATE ai_model_call SET input_tokens = :input, cached_input_tokens = :cached, output_tokens = :output,
                    duration_ms = :elapsed, status = :status, estimated_usd = :cost WHERE id = :id
                """).param("input", usage.input()).param("cached", usage.cached()).param("output", usage.output())
                .param("elapsed", elapsed).param("status", status).param("cost", estimatedUsd).param("id", id).update();
    }

    public static class AiRateLimitException extends ApiException {
        public AiRateLimitException() {
            super(429, "AI 分析请求过于频繁，请稍后重试");
        }
    }
}
