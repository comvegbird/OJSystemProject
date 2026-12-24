package com.oj.service;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.oj.dto.ApiDtos.JudgeHeartbeatRequest;
import com.oj.dto.ApiDtos.JudgeResultRequest;
import com.oj.dto.ApiDtos.JudgeStartResponse;
import com.oj.entity.*;
import com.oj.mapper.*;
import com.oj.outbox.JudgeOutbox;
import com.oj.redis.RedisService;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.time.ZoneOffset;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.stream.Collectors;

@Service
public class JudgeService {
    private final JudgeJobMapper jobMapper;
    private final SubmissionMapper submissionMapper;
    private final ProblemMapper problemMapper;
    private final TestCaseMapper testCaseMapper;
    private final RedisService redisService;
    private final JudgeOutbox outbox;
    private final ObjectMapper objectMapper;
    private final int leaseSeconds;

    private static final Set<String> TERMINAL = Set.of("AC", "WA", "TLE", "MLE", "RE", "CE", "SYSTEM_ERROR");
    private static final int MAX_ATTEMPTS = 3;

    public JudgeService(JudgeJobMapper jobMapper, SubmissionMapper submissionMapper,
                        ProblemMapper problemMapper, TestCaseMapper testCaseMapper,
                        RedisService redisService, JudgeOutbox outbox, ObjectMapper objectMapper,
                        @Value("${app.judge-lease-seconds}") int leaseSeconds) {
        this.jobMapper = jobMapper;
        this.submissionMapper = submissionMapper;
        this.problemMapper = problemMapper;
        this.testCaseMapper = testCaseMapper;
        this.redisService = redisService;
        this.outbox = outbox;
        this.objectMapper = objectMapper;
        this.leaseSeconds = leaseSeconds;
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
    public JudgeStartResponse start(Long jobId, int attempt) {
        JudgeJob job = lockJob(jobId);
        if (!"PENDING".equals(job.getStatus()) || attempt != job.getRetryCount()) {
            return new JudgeStartResponse(jobId, job.getSubmissionId(), null, job.getStatus(), null);
        }
        String token = UUID.randomUUID().toString();
        jobMapper.start(jobId, token, leaseSeconds);

        Submission submission = submissionMapper.findById(job.getSubmissionId());
        submission.setStatus("RUNNING");
        LocalDateTime now = LocalDateTime.now(ZoneOffset.UTC);
        submission.setStartedAt(now);
        submission.setUpdatedAt(now);
        submissionMapper.updateState(submission);
        redisService.putStatusAfterCommit(submission.getId(), "RUNNING", job.getVersion() + 1);
        return new JudgeStartResponse(jobId, submission.getId(), token, "RUNNING", leaseSeconds);
    }

    @Transactional
    public void heartbeat(Long jobId, JudgeHeartbeatRequest request) {
        Integer passed = request.passedCases();
        Integer total = request.totalCases();
        if ((passed == null) != (total == null) || passed != null && passed > total) {
            throw new AuthService.ApiException(400, "样例进度无效");
        }
        int updated = jobMapper.heartbeat(jobId, request.executionToken(), leaseSeconds);
        if (updated == 0) throw new AuthService.ApiException(409, "任务租约无效");
        if (passed != null) {
            JudgeJob job = jobMapper.findById(jobId);
            redisService.putStatusAfterCommit(job.getSubmissionId(), "RUNNING", job.getVersion(),
                    Map.of("passedCases", passed, "totalCases", total));
        }
    }

    @Transactional
    public boolean result(JudgeResultRequest request) {
        JudgeJob job = lockJob(request.jobId());
        requireExecutionToken(job, request.executionToken());
        String status = request.status().toUpperCase(Locale.ROOT);
        if (!TERMINAL.contains(status)) {
            throw new AuthService.ApiException(400, "非终态");
        }
        if (status.equals(job.getStatus())) return true;
        if (!"RUNNING".equals(job.getStatus()) || jobMapper.complete(job.getId(), status) == 0) {
            throw new AuthService.ApiException(409, "任务租约无效或已有判题结果");
        }

        Submission submission = submissionMapper.findById(job.getSubmissionId());
        Map<Integer, Boolean> caseVisibility = testCaseMapper.findByProblemId(submission.getProblemId()).stream()
                .collect(Collectors.toMap(TestCase::getCaseNo, TestCase::getIsHidden));
        submission.setStatus(status);
        submission.setTimeUsedMs(request.timeUsedMs());
        submission.setMemoryKb(request.memoryKb());
        submission.setSampleResults(publicSamples(request.sampleResults(), caseVisibility));
        submission.setErrorMessage(request.errorMessage());
        LocalDateTime now = LocalDateTime.now(ZoneOffset.UTC);
        submission.setFinishedAt(now);
        submission.setUpdatedAt(now);
        submissionMapper.updateState(submission);
        redisService.putStatusAfterCommit(submission.getId(), status, job.getVersion() + 1);
        outbox.enqueueDiagnostics(submission, job.getId(), diagnosticCases(request.diagnostics(), caseVisibility),
                errorSummary(status));
        return false;
    }

    @Transactional
    public void retry(Long jobId, String token) {
        JudgeJob job = lockJob(jobId);
        requireExecutionToken(job, token);
        if (!"RUNNING".equals(job.getStatus())) {
            throw new AuthService.ApiException(409, "任务已完成");
        }
        recordFailure(job);
    }

    @Scheduled(fixedDelayString = "${app.judge-recovery-poll-ms}")
    @Transactional
    public void recoverExpiredJobs() {
        jobMapper.lockExpired().forEach(this::recordFailure);
    }

    private void recordFailure(JudgeJob job) {
        int attempts = job.getRetryCount() + 1;
        boolean exhausted = attempts >= MAX_ATTEMPTS;
        String status = exhausted ? "SYSTEM_ERROR" : "PENDING";
        jobMapper.recordFailure(job.getId(), status);
        Submission submission = submissionMapper.findById(job.getSubmissionId());
        submission.setStatus(status);
        if (exhausted) {
            submission.setFinishedAt(LocalDateTime.now(ZoneOffset.UTC));
            submission.setErrorMessage("Judge retry limit reached");
            outbox.enqueueDeadLetter(job.getId(), submission.getId(), attempts);
            outbox.enqueueDiagnostics(submission, job.getId(), List.of(), errorSummary(status));
        } else {
            submission.setStartedAt(null);
            outbox.enqueueExecution(job.getId(), submission.getId(), attempts, attempts * 2);
        }
        submissionMapper.updateState(submission);
        redisService.putStatusAfterCommit(submission.getId(), status, job.getVersion() + 1);
    }

    private JudgeJob lockJob(Long jobId) {
        JudgeJob job = jobMapper.lockById(jobId);
        if (job == null) throw new AuthService.ApiException(404, "判题任务不存在");
        return job;
    }

    private void requireExecutionToken(JudgeJob job, String token) {
        if (!token.equals(job.getExecutionToken())) {
            throw new AuthService.ApiException(409, "执行令牌已失效");
        }
    }

    private String publicSamples(String raw, Map<Integer, Boolean> visibility) {
        if (raw == null) return null;
        try {
            var samples = objectMapper.readTree(raw);
            if (!samples.isArray()) throw new AuthService.ApiException(400, "样例结果必须为数组");
            var allowed = objectMapper.createArrayNode();
            samples.forEach(sample -> {
                int caseNo = sample.path("caseNo").asInt(-1);
                if (Boolean.FALSE.equals(visibility.get(caseNo))) {
                    var entry = allowed.addObject().put("caseNo", caseNo).put("passed", sample.path("passed").asBoolean());
                    if (sample.path("timeUsedMs").isIntegralNumber()) {
                        entry.put("timeUsedMs", sample.path("timeUsedMs").asInt());
                    }
                }
            });
            return allowed.toString();
        } catch (JsonProcessingException e) {
            throw new AuthService.ApiException(400, "样例结果格式无效");
        }
    }

    private List<Map<String, Object>> diagnosticCases(String raw, Map<Integer, Boolean> visibility) {
        if (raw == null) return List.of();
        try {
            var cases = objectMapper.readTree(raw).path("testCases");
            if (!cases.isArray()) return List.of();
            List<Map<String, Object>> reports = new ArrayList<>();
            cases.forEach(report -> {
                int caseNo = report.path("caseId").asInt(-1);
                String status = report.path("status").asText();
                if (visibility.containsKey(caseNo) && TERMINAL.contains(status)) {
                    Map<String, Object> entry = new LinkedHashMap<>(Map.of("caseId", caseNo, "status", status,
                            "hidden", visibility.get(caseNo)));
                    if (report.path("executionTimeMs").isIntegralNumber()) {
                        entry.put("executionTimeMs", report.path("executionTimeMs").asInt());
                    }
                    reports.add(entry);
                }
            });
            return reports;
        } catch (JsonProcessingException e) {
            return List.of();
        }
    }

    private Map<String, Object> errorSummary(String status) {
        return "AC".equals(status) ? Map.of()
                : Map.of("errorType", status, "publicErrorMessage", "Judge result: " + status);
    }
}
