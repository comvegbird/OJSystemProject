package com.oj.controller;

import com.oj.dto.ApiDtos.*;
import com.oj.mongodb.DiagnosticsService;
import com.oj.mongodb.JudgeDiagnostics;
import com.oj.service.SubmissionService;
import jakarta.validation.Valid;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.web.bind.annotation.*;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Set;

@RestController
@RequestMapping("/api")
public class SubmissionController {
    private static final Set<String> CASE_VERDICTS = Set.of("AC", "WA", "TLE", "MLE", "RE", "CE", "SYSTEM_ERROR");
    private final SubmissionService submissionService;
    private final DiagnosticsService diagnosticsService;

    public SubmissionController(SubmissionService submissionService, DiagnosticsService diagnosticsService) {
        this.submissionService = submissionService;
        this.diagnosticsService = diagnosticsService;
    }

    @PostMapping("/submissions")
    @PreAuthorize("hasRole('STUDENT')")
    public ApiResponse<SubmissionCreated> create(@Valid @RequestBody SubmissionCreateRequest request) {
        return ApiResponse.ok(submissionService.create(request, userId()));
    }

    @GetMapping("/submissions/{id}")
    public ApiResponse<SubmissionDto> detail(@PathVariable Long id) {
        return ApiResponse.ok(submissionService.detail(id, userId(), role()));
    }

    @GetMapping("/submissions/{id}/diagnostics")
    public ApiResponse<JudgeDiagnostics> diagnostics(@PathVariable Long id) {
        String currentRole = role();
        var submission = submissionService.requireSubmissionAccess(id, userId(), currentRole);
        var report = diagnosticsService.findBySubmissionId(id);
        if (report != null && !"ADMIN".equals(currentRole)) {
            if (!submission.getStatus().equals(report.getJudgeResult())) return ApiResponse.ok(null);
            boolean teacher = "TEACHER".equals(currentRole);
            report.setId(null);
            report.setJobId(null);
            if (report.getTestCases() != null) {
                report.setTestCases(report.getTestCases().stream()
                        .filter(testCase -> (Boolean.FALSE.equals(testCase.get("hidden"))
                                || teacher && Boolean.TRUE.equals(testCase.get("hidden")))
                                && testCase.get("caseId") instanceof Number
                                && testCase.get("status") instanceof String verdict && CASE_VERDICTS.contains(verdict))
                        .map(testCase -> diagnosticSummary(testCase, teacher)).toList());
            }
            String verdict = report.getJudgeResult();
            String publicMsg = ("CE".equals(verdict) && submission.getErrorMessage() != null && !submission.getErrorMessage().isBlank())
                    ? submission.getErrorMessage()
                    : "Judge result: " + verdict;
            report.setDiagnostics(verdict == null || "AC".equals(verdict) ? Map.of()
                    : Map.of("errorType", verdict, "publicErrorMessage", publicMsg));
        }
        return ApiResponse.ok(report);
    }

    private Map<String, Object> diagnosticSummary(Map<String, Object> testCase, boolean teacher) {
        Map<String, Object> summary = new LinkedHashMap<>(Map.of("caseId", testCase.get("caseId"), "status", testCase.get("status")));
        if (testCase.get("executionTimeMs") instanceof Number time) summary.put("executionTimeMs", time);
        if (teacher) summary.put("hidden", testCase.get("hidden"));
        return summary;
    }

    @GetMapping("/me/submissions")
    public ApiResponse<Page<SubmissionDto>> listMine(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "20") int pageSize,
            @RequestParam(required = false) String status,
            @RequestParam(required = false) Long problemId,
            @RequestParam(required = false) Long assignmentId) {
        return ApiResponse.ok(submissionService.listMine(userId(), page, pageSize, status, problemId, assignmentId));
    }

    private Long userId() {
        return Long.valueOf(SecurityContextHolder.getContext().getAuthentication().getName());
    }

    private String role() {
        var auth = SecurityContextHolder.getContext().getAuthentication();
        return auth.getAuthorities().stream().anyMatch(a -> a.getAuthority().equals("ROLE_ADMIN")) ? "ADMIN" :
                auth.getAuthorities().stream().anyMatch(a -> a.getAuthority().equals("ROLE_TEACHER")) ? "TEACHER" : "STUDENT";
    }
}
