package com.oj.controller;

import com.oj.dto.ApiDtos.*;
import com.oj.mongodb.DiagnosticsService;
import com.oj.service.SubmissionService;
import jakarta.validation.Valid;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.web.bind.annotation.*;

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
    public ApiResponse<SubmissionCreated> create(@Valid @RequestBody SubmissionCreateRequest request) {
        return ApiResponse.ok(submissionService.create(request, userId()));
    }

    @GetMapping("/submissions/{id}")
    public ApiResponse<SubmissionDto> detail(@PathVariable Long id) {
        return ApiResponse.ok(submissionService.detail(id, userId(), role()));
    }

    @GetMapping("/submissions/{id}/diagnostics")
    public ApiResponse<com.oj.mongodb.JudgeDiagnostics> diagnostics(@PathVariable Long id) {
        submissionService.detail(id, userId(), role());
        return ApiResponse.ok(diagnosticsService.findBySubmissionId(id));
    }

    @GetMapping("/me/submissions")
    public ApiResponse<Page<SubmissionDto>> listMine(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "20") int pageSize) {
        return ApiResponse.ok(submissionService.listMine(userId(), page, pageSize));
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
