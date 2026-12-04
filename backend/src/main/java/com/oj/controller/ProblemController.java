package com.oj.controller;

import com.oj.dto.ApiDtos.*;
import com.oj.service.AuthService;
import com.oj.service.ProblemService;
import jakarta.validation.Valid;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/problems")
public class ProblemController {
    private final ProblemService problemService;

    public ProblemController(ProblemService problemService) {
        this.problemService = problemService;
    }

    @PostMapping
    @PreAuthorize("hasAnyRole('TEACHER','ADMIN')")
    public ApiResponse<ProblemDto> create(@Valid @RequestBody ProblemCreateRequest request) {
        return ApiResponse.ok(problemService.create(request, userId(), role()));
    }

    @GetMapping
    public ApiResponse<Page<ProblemDto>> list(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "20") int pageSize,
            @RequestParam(required = false) String keyword,
            @RequestParam(required = false) Integer difficulty) {
        return ApiResponse.ok(problemService.list(userId(), role(), keyword, difficulty, page, pageSize));
    }

    @GetMapping("/{id}")
    public ApiResponse<ProblemDto> detail(@PathVariable Long id) {
        return ApiResponse.ok(problemService.detail(id, userId(), role()));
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
