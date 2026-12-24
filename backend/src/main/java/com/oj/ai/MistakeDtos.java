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
                           JsonNode knowledgeLabels, List<Recommendation> recommendations, LocalDateTime readyAt,
                           Integer remainingCalls, Integer callLimit) {
        public Analysis(String state, boolean available, String failureCode, JsonNode analysis,
                        JsonNode knowledgeLabels, List<Recommendation> recommendations, LocalDateTime readyAt) {
            this(state, available, failureCode, analysis, knowledgeLabels, recommendations, readyAt, null, null);
        }
    }

    public record Totals(long mistakes, long open, long corrected, long knowledgePoints, long failures, long submissions) {}

    public record VerdictCount(String status, long count) {}

    public record DayCount(String date, long accepted, long failed) {}

    public record KnowledgeStat(Long id, String title, long mistakes, long open, long corrected, long failures) {}

    public record Stats(Totals totals, List<VerdictCount> verdicts, List<DayCount> timeline,
                        List<KnowledgeStat> knowledgePoints) {}
}
