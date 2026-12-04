package com.oj.controller;

import com.oj.dto.ApiDtos.*;
import com.oj.mongodb.DiagnosticsService;
import com.oj.service.SubmissionService;
import jakarta.validation.Valid;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

@RestController
@RequestMapping("/api")
public class SubmissionController {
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
    public ApiResponse<com.oj.mongodb.JudgeDiagnostics> diagnostics(@PathVariable Long id) {
        String currentRole = role();
        submissionService.detail(id, userId(), currentRole);
        var report = diagnosticsService.findBySubmissionId(id);
        if (report != null && "STUDENT".equals(currentRole)) {
            if (report.getTestCases() != null) {
                report.setTestCases(report.getTestCases().stream()
                        .filter(testCase -> !Boolean.TRUE.equals(testCase.get("hidden"))).toList());
            }
            String verdict = report.getJudgeResult();
            report.setDiagnostics(verdict == null || "AC".equals(verdict) ? Map.of()
                    : Map.of("errorType", verdict, "publicErrorMessage", "Judge result: " + verdict));
        }
        return ApiResponse.ok(report);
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
