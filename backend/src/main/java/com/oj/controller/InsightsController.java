package com.oj.controller;

import com.oj.ai.TeachingReview;
import com.oj.dto.ApiDtos.ApiResponse;
import com.oj.service.TeachingInsights;
import com.oj.service.ClassShowcase;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api")
public class InsightsController {
    private final TeachingInsights insights;
    private final ClassShowcase showcase;
    private final TeachingReview reviews;

    public InsightsController(TeachingInsights insights, ClassShowcase showcase, TeachingReview reviews) {
        this.insights=insights;
        this.showcase=showcase;
        this.reviews=reviews;
    }

    private long uid(Authentication auth) { return Long.parseLong(auth.getName()); }
    private String role(Authentication auth) {
        return auth.getAuthorities().stream().anyMatch(a->a.getAuthority().equals("ROLE_TEACHER")) ? "TEACHER" : "STUDENT";
    }

    @GetMapping("/teaching/overview")
    @PreAuthorize("hasRole('TEACHER')")
    public ApiResponse<?> overview(Authentication auth) {
        return ApiResponse.ok(insights.overview(uid(auth)));
    }

    @GetMapping("/teaching/analytics")
    @PreAuthorize("hasRole('TEACHER')")
    public ApiResponse<?> analytics(@RequestParam(defaultValue="0") long classId,
                                    @RequestParam(defaultValue="0") long courseId,
                                    @RequestParam(defaultValue="") String task, Authentication auth) {
        return ApiResponse.ok(insights.analytics(uid(auth),classId,courseId,task));
    }

    @GetMapping("/assignments/{id}/insights")
    @PreAuthorize("hasRole('TEACHER')")
    public ApiResponse<?> insights(@PathVariable long id, Authentication auth) {
        return ApiResponse.ok(insights.attempts(uid(auth),id));
    }

    @GetMapping("/classes/{id}/students/{student}/progress")
    @PreAuthorize("hasRole('TEACHER')")
    public ApiResponse<?> profile(@PathVariable long id,@PathVariable long student, Authentication auth) {
        return ApiResponse.ok(insights.profile(uid(auth),id,student));
    }

    @GetMapping("/leaderboard")
    @PreAuthorize("hasAnyRole('TEACHER','STUDENT')")
    public ApiResponse<?> board(@RequestParam(defaultValue="0") long classId,@RequestParam(defaultValue="0") long courseId,
                                @RequestParam(defaultValue="all") String period, Authentication auth) {
        return ApiResponse.ok(insights.board(uid(auth),role(auth),classId,courseId,period));
    }

    @GetMapping("/assignments/{id}/showcase")
    @PreAuthorize("hasAnyRole('TEACHER','STUDENT')")
    public ApiResponse<?> showcase(@PathVariable long id,Authentication auth) {
        return ApiResponse.ok(showcase.list(id,uid(auth),role(auth)));
    }

    public record Contribution(String explanation) {}

    @PostMapping("/assignments/{id}/showcase/{sid}")
    @PreAuthorize("hasRole('STUDENT')")
    public ApiResponse<?> contribute(@PathVariable long id,@PathVariable long sid,@RequestBody Contribution input,Authentication auth) {
        showcase.contribute(id,sid,uid(auth),input.explanation());
        return ApiResponse.ok(null);
    }

    @DeleteMapping("/assignments/{id}/showcase/{sid}")
    @PreAuthorize("hasRole('STUDENT')")
    public ApiResponse<?> withdraw(@PathVariable long id,@PathVariable long sid,Authentication auth) {
        showcase.withdraw(id,sid,uid(auth));
        return ApiResponse.ok(null);
    }

    @PutMapping("/assignments/{id}/showcase/{sid}")
    @PreAuthorize("hasRole('TEACHER')")
    public ApiResponse<?> review(@PathVariable long id,@PathVariable long sid,@RequestParam boolean approve,Authentication auth) {
        showcase.review(id,sid,uid(auth),approve);
        return ApiResponse.ok(null);
    }

    @PostMapping("/assignments/{id}/insights/{problem}/review")
    @PreAuthorize("hasRole('TEACHER')")
    public ApiResponse<?> generate(@PathVariable long id,@PathVariable long problem, Authentication auth) {
        return ApiResponse.ok(reviews.generate(uid(auth),id,problem));
    }
}
