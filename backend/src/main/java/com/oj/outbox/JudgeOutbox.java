package com.oj.outbox;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.oj.entity.OutboxEvent;
import com.oj.entity.Submission;
import com.oj.mapper.OutboxEventMapper;
import org.springframework.stereotype.Component;

import java.time.LocalDateTime;
import java.time.ZoneOffset;
import java.util.List;
import java.util.Map;
import java.util.UUID;

@Component
public class JudgeOutbox {
    public static final String EXECUTE = "CODE_JUDGE";
    public static final String FAILED = "JUDGE_FAILED";
    public static final String DIAGNOSTICS = "JUDGE_DIAGNOSTICS";

    private final OutboxEventMapper mapper;
    private final ObjectMapper json;

    public JudgeOutbox(OutboxEventMapper mapper, ObjectMapper json) {
        this.mapper = mapper;
        this.json = json;
    }

    public void enqueueExecution(Long jobId, Long submissionId, int attempt, int delaySeconds) {
        enqueueMessage(EXECUTE, jobId, submissionId, attempt, delaySeconds);
    }

    public void enqueueDeadLetter(Long jobId, Long submissionId, int attempts) {
        enqueueMessage(FAILED, jobId, submissionId, attempts, 0);
    }

    public void enqueueDiagnostics(Submission submission, Long jobId, List<Map<String, Object>> cases,
                                   Map<String, Object> diagnostics) {
        save(UUID.randomUUID().toString(), DIAGNOSTICS, submission.getId(), 0,
                new Diagnostics(submission.getId(), jobId, submission.getLanguage(), submission.getStatus(),
                        cases, diagnostics));
    }

    private void enqueueMessage(String type, Long jobId, Long submissionId, int attempt, int delaySeconds) {
        String id = UUID.randomUUID().toString();
        save(id, type, submissionId, delaySeconds, Map.of("schemaVersion", "1.0", "eventId", id,
                "jobId", jobId, "submissionId", submissionId, "taskType", type, "attempt", attempt));
    }

    private void save(String id, String type, Long submissionId, int delaySeconds, Object payload) {
        OutboxEvent event = new OutboxEvent();
        event.setEventId(id);
        event.setAggregateId(submissionId);
        event.setEventType(type);
        try {
            event.setPayload(json.writeValueAsString(payload));
        } catch (JsonProcessingException e) {
            throw new IllegalStateException("Cannot serialize judge outbox event", e);
        }
        LocalDateTime now = LocalDateTime.now(ZoneOffset.UTC);
        event.setStatus("PENDING");
        event.setRetryCount(0);
        event.setNextRetryAt(now.plusSeconds(delaySeconds));
        event.setCreatedAt(now);
        mapper.insert(event);
    }

    public record Diagnostics(Long submissionId, Long jobId, String language, String result,
                              List<Map<String, Object>> testCases, Map<String, Object> diagnostics) {}
}
