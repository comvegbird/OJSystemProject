package com.oj.controller;

import com.oj.dto.ApiDtos.*;
import com.oj.service.AuthService;
import com.oj.service.JudgeService;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.web.bind.annotation.*;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.Map;

@RestController
@RequestMapping("/api/internal/judge")
public class InternalJudgeController {
    private final JudgeService judgeService;
    private final String expectedToken;

    public InternalJudgeController(JudgeService judgeService, @Value("${app.judge-token}") String expectedToken) {
        if (expectedToken == null || expectedToken.isBlank() || expectedToken.length() < 32) {
            throw new IllegalStateException("JUDGE_SERVICE_TOKEN must be a private random token of at least 32 characters");
        }
        this.judgeService = judgeService;
        this.expectedToken = expectedToken;
    }

    @GetMapping("/jobs/{id}")
    public ApiResponse<Map<String, Object>> jobData(@RequestHeader(value = "X-Judge-Token", required = false) String token,
                                                     @PathVariable Long id) {
        checkToken(token);
        return ApiResponse.ok(judgeService.jobData(id));
    }

    @PostMapping("/jobs/{id}/start")
    public ApiResponse<JudgeStartResponse> start(@RequestHeader(value = "X-Judge-Token", required = false) String token,
                                                  @PathVariable Long id,
                                                  @Valid @RequestBody(required = false) JudgeStartRequest request) {
        checkToken(token);
        return ApiResponse.ok(judgeService.start(id, request == null ? 0 : request.attempt()));
    }

    @PostMapping("/jobs/{id}/heartbeat")
    public ApiResponse<Map<String, Object>> heartbeat(@RequestHeader(value = "X-Judge-Token", required = false) String token,
                                                       @PathVariable Long id,
                                                       @Valid @RequestBody JudgeHeartbeatRequest request) {
        checkToken(token);
        judgeService.heartbeat(id, request);
        return ApiResponse.ok(Map.of("status", "ok"));
    }

    @PostMapping("/jobs/{id}/retry")
    public ApiResponse<Map<String, Object>> retry(@RequestHeader(value = "X-Judge-Token", required = false) String token,
                                                   @PathVariable Long id,
                                                   @Valid @RequestBody JudgeLeaseRequest request) {
        checkToken(token);
        judgeService.retry(id, request.executionToken());
        return ApiResponse.ok(Map.of("accepted", true));
    }

    @PostMapping("/jobs/{id}/result")
    public ApiResponse<Map<String, Object>> result(@RequestHeader(value = "X-Judge-Token", required = false) String token,
                                                    @PathVariable Long id,
                                                    @Valid @RequestBody JudgeResultRequest request) {
        checkToken(token);
        if (!request.jobId().equals(id)) throw new AuthService.ApiException(400, "jobId 与路径不一致");
        boolean duplicate = judgeService.result(request);
        return ApiResponse.ok(Map.of("accepted", true, "duplicate", duplicate));
    }

    private void checkToken(String token) {
        if (token == null || !MessageDigest.isEqual(expectedToken.getBytes(StandardCharsets.UTF_8),
                token.getBytes(StandardCharsets.UTF_8))) {
            throw new AuthService.ApiException(403, "内部令牌无效");
        }
    }
}
