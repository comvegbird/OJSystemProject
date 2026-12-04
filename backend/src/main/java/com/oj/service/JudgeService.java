package com.oj.service;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.oj.dto.ApiDtos.JudgeResultRequest;
import com.oj.dto.ApiDtos.JudgeStartResponse;
import com.oj.entity.*;
import com.oj.mapper.*;
import com.oj.mongodb.DiagnosticsService;
import com.oj.redis.RedisService;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

@Service
public class JudgeService {
    private final JudgeJobMapper jobMapper;
    private final SubmissionMapper submissionMapper;
    private final ProblemMapper problemMapper;
    private final TestCaseMapper testCaseMapper;
    private final RedisService redisService;
    private final DiagnosticsService diagnosticsService;
    private final ObjectMapper objectMapper;

    private static final Set<String> TERMINAL = Set.of("AC", "WA", "TLE", "MLE", "RE", "CE", "SYSTEM_ERROR");

    public JudgeService(JudgeJobMapper jobMapper, SubmissionMapper submissionMapper,
                        ProblemMapper problemMapper, TestCaseMapper testCaseMapper,
                        RedisService redisService, DiagnosticsService diagnosticsService,
                        ObjectMapper objectMapper) {
        this.jobMapper = jobMapper;
        this.submissionMapper = submissionMapper;
        this.problemMapper = problemMapper;
        this.testCaseMapper = testCaseMapper;
        this.redisService = redisService;
        this.diagnosticsService = diagnosticsService;
        this.objectMapper = objectMapper;
    }

    public Map<String, Object> jobData(Long jobId) {
        JudgeJob job = jobMapper.findById(jobId);
        if (job == null) throw new AuthService.ApiException(404, "判题任务不存在");
        Submission submission = submissionMapper.findById(job.getSubmissionId());
        Problem problem = problemMapper.findById(submission.getProblemId());
        List<TestCase> cases = testCaseMapper.findByProblemId(problem.getId());
        List<Map<String, Object>> caseDtos = cases.stream().map(c -> {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("caseNo", c.getCaseNo());
            m.put("input", c.getInputData());
            m.put("expectedOutput", c.getExpectedOutput());
            m.put("isHidden", c.getIsHidden());
            return m;
        }).toList();

        Map<String, Object> data = new LinkedHashMap<>();
        data.put("jobId", job.getId());
        data.put("submissionId", submission.getId());
        data.put("problemId", problem.getId());
        data.put("problemTitle", problem.getTitle());
        data.put("language", submission.getLanguage());
        data.put("code", submission.getCode());
        data.put("timeLimitMs", problem.getTimeLimitMs());
        data.put("memoryLimitKb", problem.getMemoryLimitKb());
        data.put("testCases", caseDtos);
        return data;
    }

    @Transactional
    public JudgeStartResponse start(Long jobId) {
        JudgeJob job = jobMapper.findById(jobId);
        if (job == null) throw new AuthService.ApiException(404, "判题任务不存在");
        String token = UUID.randomUUID().toString();
        int updated = jobMapper.start(jobId, token);
        if (updated == 0) throw new AuthService.ApiException(409, "任务已被领取或已完成");

        Submission submission = submissionMapper.findById(job.getSubmissionId());
        submission.setStatus("RUNNING");
        submission.setStartedAt(LocalDateTime.now());
        submission.setUpdatedAt(LocalDateTime.now());
        submissionMapper.updateState(submission);
        redisService.putStatus(submission.getId(), "RUNNING", 1);
        return new JudgeStartResponse(jobId, submission.getId(), token, "RUNNING");
    }

    public void heartbeat(Long jobId, String token) {
        int updated = jobMapper.heartbeat(jobId, token);
        if (updated == 0) throw new AuthService.ApiException(409, "任务租约无效");
    }

    @Transactional
    public void result(JudgeResultRequest request) {
        JudgeJob job = jobMapper.findById(request.jobId());
        if (job == null) throw new AuthService.ApiException(404, "判题任务不存在");
        if (!request.executionToken().equals(job.getExecutionToken())) {
            throw new AuthService.ApiException(403, "执行令牌无效");
        }
        if (!TERMINAL.contains(request.status().toUpperCase())) {
            throw new AuthService.ApiException(400, "非终态");
        }
        int updated = jobMapper.complete(request.jobId(), request.executionToken(), request.status().toUpperCase());
        if (updated == 0) throw new AuthService.ApiException(409, "任务状态已变更");

        Submission submission = submissionMapper.findById(job.getSubmissionId());
        submission.setStatus(request.status().toUpperCase());
        submission.setTimeUsedMs(request.timeUsedMs());
        submission.setMemoryKb(request.memoryKb());
        submission.setSampleResults(request.sampleResults());
        submission.setErrorMessage(request.errorMessage());
        submission.setFinishedAt(LocalDateTime.now());
        submission.setUpdatedAt(LocalDateTime.now());
        submissionMapper.updateState(submission);

        redisService.putStatus(submission.getId(), submission.getStatus(), job.getVersion() + 1);
        Map<String, Object> diagnostics = new LinkedHashMap<>();
        try {
            Object parsedDiagnostics = request.diagnostics() == null ? null
                    : objectMapper.readValue(request.diagnostics(), Map.class);
            if (parsedDiagnostics instanceof Map<?, ?> map) {
                diagnostics.putAll((Map<String, Object>) map);
            }
            if (request.errorMessage() != null) {
                diagnostics.putIfAbsent("errorType", request.errorMessage());
                diagnostics.putIfAbsent("publicErrorMessage", request.errorMessage());
            }
        } catch (Exception e) {
            diagnostics.put("errorType", request.errorMessage());
            diagnostics.put("publicErrorMessage", request.errorMessage());
        }
        Object testCases;
        try {
            testCases = request.sampleResults() == null ? java.util.List.of()
                    : objectMapper.readValue(request.sampleResults(), List.class);
        } catch (Exception e) {
            testCases = java.util.List.of();
        }
        diagnosticsService.save(submission.getId(), job.getId(), submission.getLanguage(), submission.getStatus(),
                testCases, diagnostics);
    }
}
