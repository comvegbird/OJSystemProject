package com.oj.dto;

import jakarta.validation.constraints.*;

import java.time.LocalDateTime;
import java.util.List;

public final class SolutionDtos {
    private SolutionDtos() {}

    public enum Kind { ACCEPTED_REFERENCE, TEACHING_COMPARISON }

    public record WriteRequest(
            @Positive Long problemId, @Positive Long assignmentId, @Positive Integer expectedRevision,
            @NotNull Kind kind,
            @NotBlank @Size(max = 200) String title,
            @NotBlank @Size(max = 100) String strategy,
            @NotBlank @Size(max = 12000) String approach,
            @NotBlank @Size(max = 240) String timeComplexity,
            @NotBlank @Size(max = 240) String spaceComplexity,
            @NotBlank @Size(max = 32) String language,
            @NotBlank @Size(max = 64000) String referenceCode,
            @Size(max = 8000) String teacherComment,
            @Size(max = 12) List<@NotBlank @Size(max = 48) String> tags,
            @Positive Long sourceSubmissionId) {}

    public record Content(Kind kind, String title, String strategy, String approach, String timeComplexity,
                          String spaceComplexity, String language, String referenceCode, String teacherComment,
                          List<String> tags, Long sourceSubmissionId) {}

    public record PublishRequest(@NotNull @Positive Integer revision, LocalDateTime availableFrom) {}

    public record Summary(Long id, int revision, String title, String strategy, String timeComplexity,
                          String spaceComplexity, String kind, List<String> tags, LocalDateTime availableFrom) {}

    public record Detail(Summary summary, Long problemId, String approach, String language,
                         String referenceCode, String teacherComment) {}

    public record ManagedSummary(Long id, String title, String strategy, String state, int latestRevision,
                                 Integer publishedRevision, LocalDateTime availableFrom) {}

    public record Version(int revision, String title, LocalDateTime createdAt) {}

    public record ManagedDetail(Long problemId, Long assignmentId, ManagedSummary solution,
                                Content content, int revision, List<Version> versions) {}

    public record Candidate(Long id, Long studentId, String studentName, String language, String status,
                            Integer timeUsedMs, Integer memoryUsedKb, LocalDateTime createdAt,
                            String publicationPermissionStatus) {}
}
