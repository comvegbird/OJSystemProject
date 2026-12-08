package com.oj.ai;

import com.fasterxml.jackson.databind.JsonNode;
import java.time.LocalDateTime;
import java.util.List;

public final class MistakeDtos {
    private MistakeDtos() {}

    public record Knowledge(Long id, String title) {}

    public record Mistake(Long problemId, String title, Long assignmentId, String state,
                          Long latestAttemptId, Long failedCount, LocalDateTime lastAttemptAt,
                          List<Knowledge> knowledgePoints) {}

    public record Attempt(Long id, Long assignmentId, String status, Boolean practice, LocalDateTime createdAt,
                          Integer timeUsedMs, Integer memoryKb, String analysisState) {}

    public record Detail(Mistake mistake, Long latestFailureId, Long selectedFailureId, Long correctionId, List<Attempt> attempts,
                         int page, int pageSize, long total) {}

    public record Candidate(Long problemId, String title, Integer difficulty, Long assignmentId) {}

    public record Recommendation(Long problemId, String title, Integer difficulty, Long assignmentId, String reason,
                                 List<Attempt> feedback) {}

    public record Analysis(String state, boolean available, String failureCode, JsonNode analysis,
                           JsonNode knowledgeLabels, List<Recommendation> recommendations, LocalDateTime readyAt) {}
}
