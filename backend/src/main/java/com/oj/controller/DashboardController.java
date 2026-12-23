package com.oj.controller;

import com.oj.ai.DashboardObservation;
import com.oj.dto.ApiDtos.ApiResponse;
import com.oj.service.TeachingInsights;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/teaching/dashboard")
@PreAuthorize("hasRole('TEACHER')")
public class DashboardController {
    private final TeachingInsights insights;
    private final DashboardObservation observation;

    public DashboardController(TeachingInsights insights, DashboardObservation observation) {
        this.insights=insights;
        this.observation=observation;
    }

    @GetMapping
    public ApiResponse<?> overview(Authentication auth) {
        long teacher=Long.parseLong(auth.getName());
        var data=new java.util.LinkedHashMap<>(insights.dashboard(teacher));
        data.put("observation",observation.read(teacher,data));
        return ApiResponse.ok(data);
    }

    @PostMapping("/observation")
    public ApiResponse<?> generate(Authentication auth) {
        long teacher=Long.parseLong(auth.getName());
        return ApiResponse.ok(observation.generate(teacher,insights.dashboard(teacher)));
    }
}
