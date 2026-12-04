package com.oj.mongodb;

import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.data.mongodb.core.query.Criteria;
import org.springframework.data.mongodb.core.query.Query;
import org.springframework.data.mongodb.core.query.Update;
import org.springframework.stereotype.Service;

import java.time.Instant;
import java.util.Date;
import java.util.List;
import java.util.Map;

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

    @SuppressWarnings("unchecked")
    public void save(Long submissionId, Long jobId, String language, String result,
                     Object testCases, Map<String, Object> diagnostics) {
        try {
            Query query = new Query(Criteria.where("submissionId").is(submissionId));
            Update update = new Update()
                    .setOnInsert("submissionId", submissionId)
                    .set("jobId", jobId)
                    .set("schemaVersion", "1.0")
                    .set("language", language)
                    .set("judgeResult", result)
                    .set("testCases", testCases instanceof List<?> ? testCases : List.of())
                    .set("diagnostics", diagnostics)
                    .set("createdAt", Date.from(Instant.now()));
            mongoTemplate.upsert(query, update, JudgeDiagnostics.class);
        } catch (Exception e) {
            System.err.println("MongoDB diagnostics write failed: " + e.getMessage());
        }
    }
}
