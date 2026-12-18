package com.oj.service;

import com.oj.dto.ApiDtos.*;
import com.oj.entity.*;
import com.oj.mapper.*;
import com.oj.outbox.JudgeOutbox;
import com.oj.redis.RedisService;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.time.ZoneOffset;
import java.time.temporal.ChronoUnit;
import java.util.List;
import java.util.Map;
import java.util.Locale;
import java.util.Set;

@Service
public class SubmissionService {
    private static final Set<String> STATUSES = Set.of("PENDING", "RUNNING", "AC", "WA", "TLE", "MLE", "RE", "CE", "SYSTEM_ERROR");
    private final SubmissionMapper submissionMapper;
    private final ProblemMapper problemMapper;
    private final JudgeJobMapper judgeJobMapper;
    private final JudgeOutbox judgeOutbox;
    private final RedisService redisService;
    private final TeachingService teachingService;

    @Value("${app.submission-rate-limit}")
    int rateLimit;
    @Value("${app.submission-rate-window-seconds}")
    int rateWindowSeconds;

    public SubmissionService(SubmissionMapper submissionMapper, ProblemMapper problemMapper,
                             JudgeJobMapper judgeJobMapper, JudgeOutbox judgeOutbox,
                             RedisService redisService,
                             TeachingService teachingService) {
        this.submissionMapper = submissionMapper;
        this.problemMapper = problemMapper;
        this.judgeJobMapper = judgeJobMapper;
        this.judgeOutbox = judgeOutbox;
        this.redisService = redisService;
        this.teachingService = teachingService;
    }

    @Transactional
    public SubmissionCreated create(SubmissionCreateRequest request, Long userId) {
        Problem problem = problemMapper.readForSubmission(request.problemId());
        if (problem == null) throw new AuthService.ApiException(404, "题目不存在");
        if (!"public".equals(problem.getVisibility())
                && !("class".equals(problem.getVisibility()) && request.assignmentId() != null)) {
            throw new AuthService.ApiException(404, "题目不存在");
        }
        String language = request.language() == null ? "python" : request.language().toLowerCase();
        if (!"python".equals(language)) throw new AuthService.ApiException(400, "当前仅支持 python 语言");

        LocalDateTime now = LocalDateTime.now(ZoneOffset.UTC).truncatedTo(ChronoUnit.MILLIS);
        if (request.assignmentId() != null) {
            var assignment = teachingService.requireStudentAssignment(request.assignmentId(), userId, request.practice(), now);
            teachingService.requireProblemInAssignment(assignment.getId(), problem.getId());
        }

        RedisService.RateLimit quota;
        try {
            quota = redisService.incrementRateLimit(userId, rateWindowSeconds);
        } catch (Exception e) {
            throw new AuthService.ApiException(503, "提交服务暂时不可用，请稍后重试");
        }
        if (quota.count() > rateLimit) throw new SubmissionRateLimitException(quota.retryAfterSeconds());

        Submission submission = new Submission();
        submission.setUserId(userId);
        submission.setProblemId(problem.getId());
        submission.setAssignmentId(request.assignmentId());
        submission.setIsPractice(request.assignmentId() == null || request.practice());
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

        judgeOutbox.enqueueExecution(job.getId(), submission.getId(), 0, 0);
        redisService.putStatusAfterCommit(submission.getId(), "PENDING", 0);
        return new SubmissionCreated(submission.getId(), submission.getStatus(), submission.getCreatedAt());
    }

    public Page<SubmissionDto> listMine(Long userId, int page, int pageSize, String status, Long problemId, Long assignmentId) {
        long offset = ProblemService.pageOffset(page, pageSize);
        status = normalizeStatus(status);
        List<Submission> rows = submissionMapper.findByUser(userId, status, problemId, assignmentId, offset, pageSize);
        long total = submissionMapper.countByUser(userId, status, problemId, assignmentId);
        List<SubmissionDto> items = rows.stream().map(row -> toDto(row, Map.of())).toList();
        return new Page<>(items, page, pageSize, total);
    }

    public SubmissionDto detail(Long id, Long userId, String role) {
        Submission submission = requireSubmissionAccess(id, userId, role);
        var cached = redisService.getStatus(id);
        Map<String, Object> progress = Map.of();
        if (cached == null) {
            JudgeJob job = judgeJobMapper.findBySubmissionId(id);
            if (job != null) redisService.fillStatusIfAbsent(id, job.getStatus(), job.getVersion());
        } else if ("RUNNING".equals(submission.getStatus()) && "RUNNING".equals(cached.get("status"))
                && cached.get("version") instanceof Number version && cached.containsKey("totalCases")) {
            JudgeJob job = judgeJobMapper.findBySubmissionId(id);
            if (job != null && "RUNNING".equals(job.getStatus()) && job.getVersion() == version.longValue()) progress = cached;
        }
        return toDto(submission, progress);
    }

    public Submission requireSubmissionAccess(Long id, Long userId, String role) {
        Submission submission = submissionMapper.findById(id);
        if (submission == null) throw new AuthService.ApiException(404, "提交不存在");
        if ("STUDENT".equals(role) && !submission.getUserId().equals(userId)) {
            throw new AuthService.ApiException(403, "无权访问该提交");
        }
        if ("TEACHER".equals(role)) {
            teachingService.requireTeacherSubmissionAccess(Boolean.TRUE.equals(submission.getIsPractice())
                    ? null : submission.getAssignmentId(), userId);
        }
        return submission;
    }

    public Page<StaffSubmissionItem> listForStaff(Long userId, String role, Long assignmentId, int page, int pageSize,
                                                   String status, Long problemId, Long studentId, String keyword) {
        boolean admin = "ADMIN".equals(role);
        if (assignmentId != null) {
            teachingService.requireAssignmentManagement(assignmentId, userId, role);
        } else if (!admin) {
            throw new AuthService.ApiException(403, "全站提交仅管理员可查");
        }
        long offset = ProblemService.pageOffset(page, pageSize);
        if ((studentId != null && studentId < 1) || (problemId != null && problemId < 1)
                || (keyword != null && keyword.length() > 100)) {
            throw new AuthService.ApiException(400, "筛选条件无效");
        }
        String verdict = normalizeStatus(status);
        String search = keyword == null ? null : keyword.trim();
        var items = submissionMapper.findForStaff(assignmentId, verdict, problemId, studentId, search, admin, offset, pageSize);
        long total = submissionMapper.countForStaff(assignmentId, verdict, problemId, studentId, search);
        return new Page<>(items, page, pageSize, total);
    }

    private String normalizeStatus(String status) {
        if (status == null || status.isBlank()) return null;
        String normalized = status.trim().toUpperCase(Locale.ROOT);
        if ("QUEUED".equals(normalized)) return "PENDING";
        if (!STATUSES.contains(normalized)) throw new AuthService.ApiException(400, "判定状态无效");
        return normalized;
    }

    private SubmissionDto toDto(Submission submission, Map<String, Object> progress) {
        Problem problem = problemMapper.findById(submission.getProblemId());
        return new SubmissionDto(submission.getId(), submission.getProblemId(), problem.getTitle(),
                submission.getLanguage(), submission.getStatus(), submission.getCode(),
                submission.getTimeUsedMs(), submission.getMemoryKb(), submission.getSampleResults(),
                "ADMIN".equals(currentRole()) ? submission.getErrorMessage() : null,
                submission.getCreatedAt(), submission.getStartedAt(), submission.getFinishedAt(),
                submission.getAssignmentId(), submission.getIsPractice(),
                progress.get("passedCases") instanceof Number passed ? passed.intValue() : null,
                progress.get("totalCases") instanceof Number total ? total.intValue() : null);
    }

    private String currentRole() {
        var auth = org.springframework.security.core.context.SecurityContextHolder.getContext().getAuthentication();
        if (auth == null) return "STUDENT";
        return auth.getAuthorities().stream().anyMatch(a -> a.getAuthority().equals("ROLE_ADMIN")) ? "ADMIN" :
                auth.getAuthorities().stream().anyMatch(a -> a.getAuthority().equals("ROLE_TEACHER")) ? "TEACHER" : "STUDENT";
    }

    public static class SubmissionRateLimitException extends AuthService.ApiException {
        private final long retryAfterSeconds;

        SubmissionRateLimitException(long retryAfterSeconds) {
            super(429, "提交过于频繁，请稍后重试");
            this.retryAfterSeconds = retryAfterSeconds;
        }

        public long getRetryAfterSeconds() { return retryAfterSeconds; }
    }
}
