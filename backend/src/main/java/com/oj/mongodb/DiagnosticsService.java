package com.oj.mongodb;

import com.oj.outbox.JudgeOutbox;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.data.mongodb.core.query.Criteria;
import org.springframework.data.mongodb.core.query.Query;
import org.springframework.data.mongodb.core.query.Update;
import org.springframework.stereotype.Service;

import java.time.Instant;
import java.util.Date;

@Service
public class DiagnosticsService {
    private final MongoTemplate mongoTemplate;

    public DiagnosticsService(MongoTemplate mongoTemplate) {
        this.mongoTemplate = mongoTemplate;
    }

    public JudgeDiagnostics findBySubmissionId(Long submissionId) {
        try {
            Query query = new Query(Criteria.where("submissionId").is(submissionId));
            return mongoTemplate.findOne(query, JudgeDiagnostics.class);
        } catch (Exception e) {
            return null;
        }
    }

    public void save(JudgeOutbox.Diagnostics report) {
        Query query = new Query(Criteria.where("submissionId").is(report.submissionId()));
        Update update = new Update()
                .setOnInsert("submissionId", report.submissionId())
                .setOnInsert("createdAt", Date.from(Instant.now()))
                .set("jobId", report.jobId())
                .set("schemaVersion", "1.0")
                .set("language", report.language())
                .set("judgeResult", report.result())
                .set("testCases", report.testCases())
                .set("diagnostics", report.diagnostics());
        mongoTemplate.upsert(query, update, JudgeDiagnostics.class);
    }
}
