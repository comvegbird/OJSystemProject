package com.oj.dto;

import com.fasterxml.jackson.annotation.JsonInclude;
import jakarta.validation.Valid;
import jakarta.validation.constraints.*;
import java.time.LocalDateTime;
import java.util.List;

public final class ApiDtos {
    private ApiDtos() {}

    public record ApiResponse<T>(int code, String message, T data) {
        public static <T> ApiResponse<T> ok(T data) {
            return new ApiResponse<>(0, "ok", data);
        }
    }

    public record Page<T>(List<T> items, int page, int pageSize, long total) {}

    public record LoginRequest(
            @NotBlank @Size(max = 64) String username,
            @NotBlank @Size(max = 128) String password
    ) {}

    public record UserDto(Long id, String username, String displayName, String role, String status, boolean isSuper) {
        public UserDto(Long id, String username, String displayName, String role, String status) {
            this(id, username, displayName, role, status, false);
        }
    }

    public record ChangePasswordRequest(
            @NotBlank @Size(max = 128) String currentPassword,
            @NotBlank @Size(min = 6, max = 72) String newPassword
    ) {}

    public record LoginData(String token, String tokenType, long expiresIn, UserDto user) {}

    public record SampleRequest(
            @NotNull @Size(max = 10000) String input,
            @NotNull @Size(max = 10000) String output,
            @Size(max = 2000) String explanation
    ) {}

    public record HiddenCaseRequest(
            @NotNull @Size(max = 500000) String input,
            @NotNull @Size(max = 10000) String output
    ) {}

    public record ProblemCreateRequest(
            @NotBlank @Size(max = 200) String title,
            @NotBlank @Size(max = 20000) String statement,
            @Min(1) @Max(4) Integer difficulty,
            @Size(max = 10) List<@NotBlank @Size(max = 20) String> tags,
            @NotEmpty @Size(max = 10) List<@NotNull @Valid SampleRequest> samples,
            @Size(max = 50) List<@NotNull @Valid HiddenCaseRequest> hiddenTestCases,
            @Pattern(regexp = "public|class|hidden") String visibility,
            @Min(100) @Max(10000) Integer timeLimitMs,
            @Min(1024) @Max(1048576) Integer memoryLimitKb
    ) {}

    public record ProblemUpdateRequest(
            @Size(min = 1, max = 200) String title,
            @Size(min = 1, max = 20000) String statement,
            @Min(1) @Max(4) Integer difficulty,
            @Size(max = 10) List<@NotBlank @Size(max = 20) String> tags,
            @Pattern(regexp = "public|class|hidden") String visibility,
            @Min(100) @Max(10000) Integer timeLimitMs,
            @Min(1024) @Max(1048576) Integer memoryLimitKb
    ) {}

    public record ProblemTestCasesRequest(
            @NotEmpty @Size(max = 10) List<@NotNull @Valid SampleRequest> samples,
            @NotNull @Size(max = 50) List<@NotNull @Valid HiddenCaseRequest> hiddenTestCases
    ) {}

    public record ProblemDto(
            Long id,
            String title,
            String statement,
            Integer difficulty,
            List<String> tags,
            String visibility,
            Integer timeLimitMs,
            Integer memoryLimitKb,
            LocalDateTime createdAt,
            boolean canManage,
            List<SampleDto> samples,
            Integer hiddenTestCaseCount,
            CreatorDto createdBy
    ) {}

    public record SampleDto(Integer caseNo, String input, String output, String explanation) {}

    public record CreatorDto(Long id, String displayName) {}

    public record SubmissionCreateRequest(
            @NotNull @Positive Long problemId,
            @NotBlank @Size(max = 200000) String code,
            @Size(max = 32) String language,
            @Positive Long assignmentId,
            boolean practice
    ) {
        public SubmissionCreateRequest(Long problemId, String code, String language, Long assignmentId) {
            this(problemId, code, language, assignmentId, false);
        }
    }

    public record SubmissionCreated(Long id, String status, LocalDateTime createdAt) {}

    public record StaffSubmissionItem(
            Long id, Long userId, String username, String displayName,
            Long problemId, String problemTitle, Long assignmentId, Boolean isPractice, String language, String status,
            Integer timeUsedMs, Integer memoryKb, String errorMessage, LocalDateTime createdAt, LocalDateTime finishedAt
    ) {}

    public record SubmissionDto(
            Long id,
            Long problemId,
            String problemTitle,
            String language,
            String status,
            String code,
            Integer timeUsedMs,
            Integer memoryKb,
            String sampleResults,
            String errorMessage,
            LocalDateTime createdAt,
            LocalDateTime startedAt,
            LocalDateTime finishedAt,
            Long assignmentId,
            Boolean isPractice,
            Integer passedCases,
            Integer totalCases
    ) {}

    public record JudgeStartResponse(Long jobId, Long submissionId, String executionToken, String status,
                                     Integer leaseSeconds) {}

    public record JudgeStartRequest(@NotNull @PositiveOrZero Integer attempt) {}

    public record JudgeLeaseRequest(@NotBlank String executionToken) {}

    public record JudgeHeartbeatRequest(@NotBlank String executionToken,
                                        @PositiveOrZero Integer passedCases, @PositiveOrZero Integer totalCases) {}

    public record JudgeResultRequest(
            @NotNull Long jobId,
            @NotBlank String executionToken,
            @NotBlank String status,
            @PositiveOrZero Integer timeUsedMs,
            @PositiveOrZero Integer memoryKb,
            String sampleResults,
            @Size(max = 500) String errorMessage,
            String diagnostics
    ) {}

    public record HealthDto(String status, String database, String redis, String mongodb, String rabbitmq) {}
}
