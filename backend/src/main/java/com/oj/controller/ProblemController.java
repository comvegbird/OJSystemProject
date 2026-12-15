package com.oj.controller;

import com.oj.dto.ApiDtos.*;
import com.oj.service.ProblemService;
import com.oj.service.TeachingService;
import jakarta.validation.Valid;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api/problems")
public class ProblemController {
    private final ProblemService problemService;
    private final TeachingService teachingService;

    public ProblemController(ProblemService problemService, TeachingService teachingService) {
        this.problemService = problemService;
        this.teachingService = teachingService;
    }

    @PostMapping
    @PreAuthorize("hasAnyRole('TEACHER','ADMIN')")
    public ApiResponse<ProblemDto> create(@Valid @RequestBody ProblemCreateRequest request) {
        return ApiResponse.ok(problemService.create(request, userId(), role()));
    }

    @PatchMapping("/{id}")
    @PreAuthorize("hasAnyRole('TEACHER','ADMIN')")
    public ApiResponse<ProblemDto> update(@PathVariable Long id, @Valid @RequestBody ProblemUpdateRequest request) {
        return ApiResponse.ok(problemService.update(id, request, userId(), role()));
    }

    @PutMapping("/{id}/test-cases")
    @PreAuthorize("hasAnyRole('TEACHER','ADMIN')")
    public ApiResponse<ProblemDto> replaceTestCases(@PathVariable Long id, @Valid @RequestBody ProblemTestCasesRequest request) {
        return ApiResponse.ok(problemService.replaceTestCases(id, request, userId(), role()));
    }

    @GetMapping
    public ApiResponse<Page<ProblemDto>> list(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "20") int pageSize,
            @RequestParam(required = false) String keyword,
            @RequestParam(required = false) Integer difficulty,
            @RequestParam(required = false) String tag,
            @RequestParam(required = false) String visibility) {
        return ApiResponse.ok(problemService.list(userId(), role(), keyword, difficulty, tag, null, null, page, pageSize, visibility));
    }

    @GetMapping("/{id}")
    public ApiResponse<ProblemDto> detail(@PathVariable Long id, @RequestParam(required = false) Long assignmentId) {
        if (assignmentId != null) {
            return ApiResponse.ok(teachingService.assignmentProblem(assignmentId, id, userId(), role()));
        }
        return ApiResponse.ok(problemService.detail(id, userId(), role()));
    }

    @PutMapping("/{id}/knowledge-points")
    @PreAuthorize("hasAnyRole('TEACHER','ADMIN')")
    public ApiResponse<Void> setKnowledgePoints(@PathVariable Long id,
                                               @Valid @RequestBody com.oj.dto.TeachingDtos.ProblemKnowledgePointsRequest request) {
        teachingService.setProblemKnowledgePoints(id, request.knowledgePointIds(), userId(), role());
        return ApiResponse.ok(null);
    }

    @GetMapping("/{id}/knowledge-points")
    @PreAuthorize("hasAnyRole('TEACHER','ADMIN')")
    public ApiResponse<List<Long>> knowledgePoints(@PathVariable Long id) {
        return ApiResponse.ok(teachingService.listProblemKnowledgePoints(id, userId(), role()));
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
