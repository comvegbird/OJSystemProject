package com.oj.controller;

import com.oj.dto.ApiDtos.ApiResponse;
import com.oj.dto.ApiDtos.Page;
import com.oj.dto.SolutionDtos.*;
import com.oj.service.ReferenceSolutionService;
import jakarta.validation.Valid;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

import java.security.Principal;

@RestController
@RequestMapping("/api")
public class ReferenceSolutionController {
    private final ReferenceSolutionService solutions;

    public ReferenceSolutionController(ReferenceSolutionService solutions) {
        this.solutions = solutions;
    }

    @GetMapping("/assignments/{id}/solution-candidates")
    @PreAuthorize("hasRole('TEACHER')")
    public ApiResponse<Page<Candidate>> candidates(
            @PathVariable Long id, @RequestParam Long problemId, Principal caller,
            @RequestParam(defaultValue = "1") int page, @RequestParam(defaultValue = "20") int pageSize) {
        return ApiResponse.ok(solutions.candidates(id, problemId, userId(caller), page, pageSize));
    }

    @PostMapping("/solutions")
    @PreAuthorize("hasRole('TEACHER')")
    public ApiResponse<ManagedDetail> create(@Valid @RequestBody WriteRequest request, Principal caller) {
        return ApiResponse.ok(solutions.create(request, userId(caller)));
    }

    @PutMapping("/solutions/{id}")
    @PreAuthorize("hasRole('TEACHER')")
    public ApiResponse<ManagedDetail> update(@PathVariable Long id, @Valid @RequestBody WriteRequest request,
                                             Principal caller) {
        return ApiResponse.ok(solutions.update(id, request, userId(caller)));
    }

    @PostMapping("/solutions/{id}/publish")
    @PreAuthorize("hasRole('TEACHER')")
    public ApiResponse<ManagedDetail> publish(@PathVariable Long id, @Valid @RequestBody PublishRequest request,
                                              Principal caller) {
        return ApiResponse.ok(solutions.publish(id, request, userId(caller)));
    }

    @DeleteMapping("/solutions/{id}")
    @PreAuthorize("hasRole('TEACHER')")
    public ApiResponse<Void> withdraw(@PathVariable Long id, Principal caller) {
        solutions.withdraw(id, userId(caller));
        return ApiResponse.ok(null);
    }

    @GetMapping("/problems/{id}/solutions/manage")
    @PreAuthorize("hasRole('TEACHER')")
    public ApiResponse<Page<ManagedSummary>> listOwned(
            @PathVariable Long id, @RequestParam(required = false) Long assignmentId, Principal caller,
            @RequestParam(defaultValue = "1") int page, @RequestParam(defaultValue = "20") int pageSize) {
        return ApiResponse.ok(solutions.listOwned(id, assignmentId, userId(caller), page, pageSize));
    }

    @GetMapping("/solutions/{id}/revisions")
    @PreAuthorize("hasRole('TEACHER')")
    public ApiResponse<ManagedDetail> managed(@PathVariable Long id, @RequestParam(required = false) Integer revision,
                                               Principal caller) {
        return ApiResponse.ok(solutions.managed(id, revision, userId(caller)));
    }

    @GetMapping("/problems/{id}/solutions")
    @PreAuthorize("hasRole('STUDENT')")
    public ApiResponse<Page<Summary>> published(
            @PathVariable Long id, @RequestParam(required = false) Long assignmentId, Principal caller,
            @RequestParam(required = false) String strategy, @RequestParam(required = false) String tag,
            @RequestParam(defaultValue = "1") int page, @RequestParam(defaultValue = "20") int pageSize) {
        return ApiResponse.ok(solutions.published(id, assignmentId, userId(caller), strategy, tag, page, pageSize));
    }

    @GetMapping("/solutions/{id}")
    @PreAuthorize("hasRole('STUDENT')")
    public ApiResponse<Detail> detail(@PathVariable Long id, @RequestParam(required = false) Long assignmentId,
                                      Principal caller) {
        return ApiResponse.ok(solutions.publishedDetail(id, assignmentId, userId(caller)));
    }

    private Long userId(Principal caller) {
        return Long.valueOf(caller.getName());
    }
}
