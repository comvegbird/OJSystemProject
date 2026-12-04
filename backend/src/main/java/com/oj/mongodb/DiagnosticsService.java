package com.oj.mongodb;

import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.stereotype.Service;

import java.time.Instant;
import java.util.Map;

@Service
public class DiagnosticsService {
    private final MongoTemplate mongoTemplate;

    public DiagnosticsService(MongoTemplate mongoTemplate) {
        this.mongoTemplate = mongoTemplate;
    }

    public void save(Long submissionId, Long jobId, String language, String result,
                     Object testCases, Map<String, Object> diagnostics) {
        try {
            JudgeDiagnostics doc = new JudgeDiagnostics();
            doc.setSubmissionId(submissionId);
            doc.setJobId(jobId);
            doc.setSchemaVersion("1.0");
            doc.setLanguage(language);
            doc.setJudgeResult(result);
            doc.setTestCases(testCases instanceof java.util.List<?> list
                    ? (java.util.List<Map<String, Object>>) list : java.util.List.of());
            doc.setDiagnostics(diagnostics);
            doc.setCreatedAt(Instant.now());
            mongoTemplate.save(doc);
        } catch (Exception e) {
            System.err.println("MongoDB diagnostics write failed: " + e.getMessage());
        }
    }
}
