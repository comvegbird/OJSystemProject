package com.oj.controller;

import com.oj.ai.MistakeDtos.*;
import com.oj.ai.MistakeService;
import com.oj.dto.ApiDtos.ApiResponse;
import com.oj.dto.ApiDtos.Page;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

import java.security.Principal;
import java.util.List;

@RestController
@RequestMapping("/api/me")
@PreAuthorize("hasRole('STUDENT')")
public class MistakeController {
    private final MistakeService mistakes;

    public MistakeController(MistakeService mistakes) {
        this.mistakes = mistakes;
    }

    @GetMapping("/mistakes")
    public ApiResponse<Page<Mistake>> list(Principal student,
            @RequestParam(required = false) String state, @RequestParam(required = false) String verdict,
            @RequestParam(required = false) Long knowledgePointId, @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "20") int pageSize) {
        return ApiResponse.ok(mistakes.list(userId(student), state, verdict, knowledgePointId, page, pageSize));
    }

    @GetMapping("/mistakes/knowledge-points")
    public ApiResponse<List<Knowledge>> knowledge(Principal student) {
        return ApiResponse.ok(mistakes.knowledgeFilters(userId(student)));
    }

    @GetMapping("/mistakes/stats")
    public ApiResponse<Stats> stats(Principal student, @RequestParam(defaultValue = "30") int days) {
        return ApiResponse.ok(mistakes.stats(userId(student), days));
    }

    @GetMapping("/mistakes/{problemId}")
    public ApiResponse<Detail> detail(Principal student, @PathVariable long problemId,
            @RequestParam(required = false) Long failureId,
            @RequestParam(defaultValue = "1") int page, @RequestParam(defaultValue = "20") int pageSize) {
        return ApiResponse.ok(mistakes.detail(userId(student), problemId, failureId, page, pageSize));
    }

    @GetMapping("/submissions/{id}/analysis")
    public ApiResponse<Analysis> analysis(Principal student, @PathVariable long id) {
        return ApiResponse.ok(mistakes.analysis(userId(student), id));
    }

    @PostMapping("/submissions/{id}/analysis")
    public ApiResponse<Analysis> request(Principal student, @PathVariable long id) {
        return ApiResponse.ok(mistakes.request(userId(student), id));
    }

    private long userId(Principal student) {
        return Long.parseLong(student.getName());
    }
}
