package com.oj.dto;

import com.oj.dto.ApiDtos.ProblemDto;
import jakarta.validation.Valid;
import jakarta.validation.constraints.*;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;

public final class TeachingDtos {
    private TeachingDtos() {}

    public record CourseDto(Long id, String code, String title, String description, Long teacherId, LocalDateTime createdAt) {}
    public record ChapterDto(Long id, Long courseId, String title, Integer sortOrder, LocalDateTime createdAt) {}
    public record KnowledgePointDto(Long id, Long chapterId, String title, String description, LocalDateTime createdAt) {}
    public record ClassDto(Long id, Long courseId, String name, Long teacherId, LocalDateTime createdAt,
                           String description, String semester, String announcement, boolean archived) {}
    public record StudentDto(Long id, String username, String displayName) {}
    public record AssignmentProblemScore(Long problemId, Integer score) {}
    public record AssignmentProblemScoreRequest(
            @NotNull @Positive Long problemId,
            @NotNull @Min(1) @Max(1000) Integer score
    ) {}
    public record AssignmentDto(Long id, Long classId, Long chapterId, String title, String description,
                                String status, LocalDateTime deadline, Long createdBy,
                                LocalDateTime createdAt, List<ProblemDto> problems, Map<Long, String> problemProgress,
                                Map<Long, Integer> problemScores, Integer totalScore) {
        public AssignmentDto(Long id, Long classId, Long chapterId, String title, String description,
                             String status, LocalDateTime deadline, Long createdBy,
                             LocalDateTime createdAt, List<ProblemDto> problems, Map<Long, String> problemProgress) {
            this(id, classId, chapterId, title, description, status, deadline, createdBy, createdAt, problems, progressOrNull(problemProgress), Map.of(), 0);
        }
        private static Map<Long, String> progressOrNull(Map<Long, String> p) { return p; }
    }
    public record AssignmentProblemProgress(Long problemId, String status) {}
    public record AssignmentStatisticsDto(Long assignmentId, long studentCount, long submissionCount,
                                           long acceptedStudents, double acceptanceRate) {}
    public record AssignmentStudentProgress(Long studentId, String username, String displayName,
                                            long acceptedProblems, long totalProblems,
                                            long earnedScore, long totalScore) {
        public AssignmentStudentProgress(Long studentId, String username, String displayName,
                                         long acceptedProblems, long totalProblems) {
            this(studentId, username, displayName, acceptedProblems, totalProblems, 0L, 0L);
        }
    }

    public record ChapterUpdateRequest(@NotBlank @Size(max = 200) String title, Integer sortOrder) {}
    public record KnowledgePointUpdateRequest(@NotBlank @Size(max = 200) String title,
                                              @Size(max = 2000) String description) {}
    public record ClassUpdateRequest(@NotBlank @Size(max = 128) String name,
                                     @Size(max = 1000) String description, @Size(max = 64) String semester,
                                     @Size(max = 2000) String announcement, Boolean archived) {}
    public record AssignmentUpdateRequest(
            @Positive Long chapterId,
            @NotBlank @Size(max = 200) String title,
            @Size(max = 5000) String description,
            LocalDateTime deadline,
            @NotEmpty List<@NotNull @Positive Long> problemIds,
            List<@NotNull @Valid AssignmentProblemScoreRequest> problemScores
    ) {
        public AssignmentUpdateRequest(Long chapterId, String title, String description,
                                       LocalDateTime deadline, List<Long> problemIds) {
            this(chapterId, title, description, deadline, problemIds, null);
        }
    }

    public record AssignmentDeadlineRequest(LocalDateTime deadline) {}

    public record CreateChapterRequest(
            @NotNull Long courseId,
            @NotBlank @Size(max = 200) String title,
            Integer sortOrder
    ) {}

    public record CreateKnowledgePointRequest(
            @NotNull Long chapterId,
            @NotBlank @Size(max = 200) String title,
            @Size(max = 2000) String description
    ) {}

    public record CreateClassRequest(
            @NotNull Long courseId,
            @NotBlank @Size(max = 128) String name,
            @Size(max = 1000) String description, @Size(max = 64) String semester,
            @Size(max = 2000) String announcement
    ) {}

    public record AddStudentRequest(@Positive Long studentId, @Size(max = 64) String username) {}

    public record ProblemKnowledgePointsRequest(
            @NotNull @Size(max = 100) List<@NotNull @Positive Long> knowledgePointIds
    ) {}

    public record CreateAssignmentRequest(
            @NotNull Long classId,
            Long chapterId,
            @NotBlank @Size(max = 200) String title,
            @Size(max = 5000) String description,
            LocalDateTime deadline,
            @NotEmpty List<@NotNull @Positive Long> problemIds,
            List<@NotNull @Valid AssignmentProblemScoreRequest> problemScores
    ) {
        public CreateAssignmentRequest(Long classId, Long chapterId, String title, String description,
                                       LocalDateTime deadline, List<Long> problemIds) {
            this(classId, chapterId, title, description, deadline, problemIds, null);
        }
    }
}
