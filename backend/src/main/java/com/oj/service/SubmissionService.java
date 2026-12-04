package com.oj.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.oj.dto.ApiDtos.*;
import com.oj.entity.*;
import com.oj.mapper.*;
import com.oj.redis.RedisService;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

@Service
public class SubmissionService {
    private final SubmissionMapper submissionMapper;
    private final ProblemMapper problemMapper;
    private final JudgeJobMapper judgeJobMapper;
    private final OutboxEventMapper outboxMapper;
    private final RedisService redisService;
    private final ObjectMapper objectMapper;
    private final TeachingService teachingService;

    @Value("${app.submission-rate-limit}")
    int rateLimit;

    public SubmissionService(SubmissionMapper submissionMapper, ProblemMapper problemMapper,
                             JudgeJobMapper judgeJobMapper, OutboxEventMapper outboxMapper,
                             RedisService redisService, ObjectMapper objectMapper,
                             TeachingService teachingService) {
        this.submissionMapper = submissionMapper;
        this.problemMapper = problemMapper;
        this.judgeJobMapper = judgeJobMapper;
        this.outboxMapper = outboxMapper;
        this.redisService = redisService;
        this.objectMapper = objectMapper;
        this.teachingService = teachingService;
    }

    @Transactional
    public SubmissionCreated create(SubmissionCreateRequest request, Long userId) {
        Problem problem = problemMapper.findById(request.problemId());
        if (problem == null) throw new AuthService.ApiException(404, "题目不存在");
        if ("class".equals(problem.getVisibility()) || "hidden".equals(problem.getVisibility())) {
            throw new AuthService.ApiException(404, "题目不存在");
        }
        String language = request.language() == null ? "python" : request.language().toLowerCase();
        if (!"python".equals(language)) throw new AuthService.ApiException(400, "当前仅支持 python 语言");

        if (request.assignmentId() != null) {
            var assignment = requireAssignment(request.assignmentId(), userId);
            teachingService.requireProblemInAssignment(assignment.getId(), problem.getId());
        }

        long count;
        try {
            count = redisService.incrementRateLimit(userId, 60);
        } catch (Exception e) {
            throw new AuthService.ApiException(503, "提交服务暂时不可用，请稍后重试");
        }
        if (count > rateLimit) throw new AuthService.ApiException(429, "提交过于频繁，请稍后重试");

        LocalDateTime now = LocalDateTime.now();
        Submission submission = new Submission();
        submission.setUserId(userId);
        submission.setProblemId(problem.getId());
        submission.setAssignmentId(request.assignmentId());
        submission.setIsPractice(request.assignmentId() == null);
        submission.setLanguage(language);
        submission.setCode(request.code());
        submission.setStatus("PENDING");
        submission.setCreatedAt(now);
        submission.setUpdatedAt(now);
        submissionMapper.insert(submission);

        JudgeJob job = new JudgeJob();
        job.setSubmissionId(submission.getId());
        job.setStatus("PENDING");
        job.setVersion(0L);
        job.setRetryCount(0);
        job.setCreatedAt(now);
        job.setUpdatedAt(now);
        judgeJobMapper.insert(job);

        OutboxEvent event = new OutboxEvent();
        event.setEventId(UUID.randomUUID().toString());
        event.setEventType("CODE_JUDGE");
        event.setAggregateId(submission.getId());
        event.setPayload(writePayload(event.getEventId(), job.getId(), submission.getId()));
        event.setStatus("PENDING");
        event.setRetryCount(0);
        event.setNextRetryAt(now);
        event.setCreatedAt(now);
        outboxMapper.insert(event);

        redisService.putStatus(submission.getId(), "PENDING", 0);
        return new SubmissionCreated(submission.getId(), submission.getStatus(), submission.getCreatedAt());
    }

    public Page<SubmissionDto> listMine(Long userId, int page, int pageSize) {
        int offset = (page - 1) * pageSize;
        List<Submission> rows = submissionMapper.findByUser(userId, offset, pageSize);
        long total = submissionMapper.countByUser(userId);
        List<SubmissionDto> items = rows.stream().map(this::toDto).toList();
        return new Page<>(items, page, pageSize, total);
    }

    public SubmissionDto detail(Long id, Long userId, String role) {
        Submission submission = submissionMapper.findById(id);
        if (submission == null) throw new AuthService.ApiException(404, "提交不存在");
        if ("STUDENT".equals(role) && !submission.getUserId().equals(userId)) {
            throw new AuthService.ApiException(403, "无权访问该提交");
        }
        var cached = redisService.getStatus(id);
        if (cached != null && ("PENDING".equals(submission.getStatus()) || "RUNNING".equals(submission.getStatus()))) {
            Object cachedStatus = cached.get("status");
            if (cachedStatus != null) submission.setStatus(cachedStatus.toString());
        }
        return toDto(submission);
    }

    private com.oj.entity.Assignment requireAssignment(Long assignmentId, Long userId) {
        return teachingService.requirePublishedAssignment(assignmentId, userId);
    }

    private SubmissionDto toDto(Submission submission) {
        Problem problem = problemMapper.findById(submission.getProblemId());
        return new SubmissionDto(submission.getId(), submission.getProblemId(), problem.getTitle(),
                submission.getLanguage(), submission.getStatus(), submission.getCode(),
                submission.getTimeUsedMs(), submission.getMemoryKb(), submission.getSampleResults(),
                "STUDENT".equals(currentRole()) ? null : submission.getErrorMessage(),
                submission.getCreatedAt(), submission.getStartedAt(), submission.getFinishedAt());
    }

    private String currentRole() {
        var auth = org.springframework.security.core.context.SecurityContextHolder.getContext().getAuthentication();
        if (auth == null) return "STUDENT";
        return auth.getAuthorities().stream().anyMatch(a -> a.getAuthority().equals("ROLE_ADMIN")) ? "ADMIN" :
                auth.getAuthorities().stream().anyMatch(a -> a.getAuthority().equals("ROLE_TEACHER")) ? "TEACHER" : "STUDENT";
    }

    private String writePayload(String eventId, Long jobId, Long submissionId) {
        try {
            Map<String, Object> payload = new LinkedHashMap<>();
            payload.put("schemaVersion", "1.0");
            payload.put("eventId", eventId);
            payload.put("jobId", jobId);
            payload.put("submissionId", submissionId);
            payload.put("taskType", "CODE_JUDGE");
            return objectMapper.writeValueAsString(payload);
        } catch (Exception e) {
            throw new IllegalStateException(e);
        }
    }
}
