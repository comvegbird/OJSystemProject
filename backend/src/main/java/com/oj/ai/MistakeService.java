package com.oj.ai;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.oj.ai.MistakeDtos.*;
import com.oj.dto.ApiDtos.Page;
import com.oj.entity.Problem;
import com.oj.entity.Submission;
import com.oj.mapper.MistakeMapper;
import com.oj.mapper.ProblemMapper;
import com.oj.service.AuthService.ApiException;
import com.oj.service.SubmissionService;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDate;
import java.time.ZoneOffset;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Set;

@Service
public class MistakeService {
    private static final List<String> VERDICTS = List.of("WA", "TLE", "MLE", "RE", "CE");
    private final MistakeMapper mistakes;
    private final ProblemMapper problems;
    private final SubmissionService submissions;
    private final AiAnalysisStore store;
    private final AiContext context;
    private final AiProperties settings;
    private final ObjectMapper json;

    public MistakeService(MistakeMapper mistakes, ProblemMapper problems, SubmissionService submissions,
                          AiAnalysisStore store, AiContext context, AiProperties settings, ObjectMapper json) {
        this.mistakes = mistakes;
        this.problems = problems;
        this.submissions = submissions;
        this.store = store;
        this.context = context;
        this.settings = settings;
        this.json = json;
    }

    @Transactional(readOnly = true)
    public Page<Mistake> list(long userId, String state, String verdict, Long knowledgePointId, int page, int pageSize) {
        long offset = offset(page, pageSize);
        if (state != null && !Set.of("OPEN", "CORRECTED").contains(state)
                || verdict != null && !AiContext.FAILURES.contains(verdict)) throw new ApiException(400, "错题筛选值无效");
        var items = mistakes.mistakes(userId, null, state, verdict, knowledgePointId, pageSize, offset)
                .stream().map(this::toMistake).toList();
        return new Page<>(items, page, pageSize, mistakes.mistakeCount(userId, null, state, verdict, knowledgePointId));
    }

    public List<Knowledge> knowledgeFilters(long userId) {
        return mistakes.knowledgeFilters(userId);
    }

    @Transactional(readOnly = true)
    public Stats stats(long userId, int days) {
        if (days < 1 || days > 365) throw new ApiException(400, "统计天数无效");
        // 错误类型按失败提交次数统计，错题总数按题目去重。days 只限制下方的每日趋势。
        var counts = new LinkedHashMap<String, Long>();
        VERDICTS.forEach(status -> counts.put(status, 0L));
        mistakes.failureCounts(userId).forEach(row -> counts.merge(row.status(), row.total(), Long::sum));
        long failures = counts.values().stream().mapToLong(Long::longValue).sum();

        // Days follow the UTC storage of created_at, so buckets stay aligned with the stored timestamps.
        LocalDate today = LocalDate.now(ZoneOffset.UTC);
        LocalDate from = today.minusDays(days - 1L);
        var byDay = new HashMap<String, long[]>();
        mistakes.dailyCounts(userId, from.atStartOfDay()).forEach(row -> byDay.put(row.day(),
                new long[]{row.accepted() == null ? 0 : row.accepted(), row.failed() == null ? 0 : row.failed()}));
        var timeline = new ArrayList<DayCount>();
        for (LocalDate day = from; !day.isAfter(today); day = day.plusDays(1)) {
            long[] row = byDay.getOrDefault(day.toString(), new long[2]);
            timeline.add(new DayCount(day.toString(), row[0], row[1]));
        }

        var knowledge = mistakes.knowledgeStats(userId).stream()
                .map(row -> new KnowledgeStat(row.id(), row.title(), row.mistakes(), row.openCount(),
                        row.correctedCount(), row.failures()))
                .toList();
        return new Stats(new Totals(mistakes.mistakeCount(userId, null, null, null, null),
                        mistakes.mistakeCount(userId, null, "OPEN", null, null),
                        mistakes.mistakeCount(userId, null, "CORRECTED", null, null),
                        knowledge.size(), failures, mistakes.submissionCount(userId)),
                counts.entrySet().stream().map(entry -> new VerdictCount(entry.getKey(), entry.getValue())).toList(),
                timeline, knowledge);
    }

    @Transactional(readOnly = true)
    public Detail detail(long userId, long problemId, Long failureId, int page, int pageSize) {
        long offset = offset(page, pageSize);
        var rows = mistakes.mistakes(userId, problemId, null, null, null, 1, 0);
        if (rows.isEmpty()) throw new ApiException(404, "错题不存在");
        Mistake mistake = toMistake(rows.getFirst());
        // 即使最近一次提交已通过，详情仍默认展示最近一次失败，也允许回看指定的历史失败。
        Long latestFailure = mistakes.latestFailure(userId, problemId);
        var failure = requireFailure(userId, failureId == null ? latestFailure : failureId);
        if (!failure.getProblemId().equals(problemId)) throw new ApiException(404, "该提交不属于此错题");
        // 用所选失败之后的第一次 AC 对比代码，避免把后续多轮修改混在一起。
        var correction = mistakes.correction(userId, problemId, failure.getCreatedAt(), failure.getId());
        var attempts = toAttempts(mistakes.timeline(userId, problemId, pageSize, offset));
        return new Detail(mistake, latestFailure, failure.getId(), correction == null ? null : correction.getId(), attempts,
                page, pageSize, mistakes.timelineCount(userId, problemId));
    }

    public Analysis analysis(long userId, long submissionId) {
        requireFailure(userId, submissionId);
        return toAnalysis(userId, store.latest(submissionId, AiContract.VERSION));
    }

    public Analysis request(long userId, long submissionId) {
        var attempt = requireFailure(userId, submissionId);
        // 停用模型后仍允许读取已有报告，但不再创建分析任务。
        if (!settings.available()) {
            var existing = store.latest(submissionId, AiContract.VERSION);
            return existing != null && "READY".equals(existing.state()) ? toAnalysis(userId, existing)
                    : new Analysis("UNAVAILABLE", false, "DISABLED", null, null, List.of(), null);
        }
        var prepared = context.prepare(attempt, requireVisibleProblem(userId, attempt.getProblemId()));
        // 请求只负责入队或复用已有任务，模型调用由 AiMistakeWorker 异步执行。
        var job = store.enqueue(userId, submissionId, prepared.hash(), AiContract.VERSION, context.configHash());
        return toAnalysis(userId, job);
    }

    Submission requireFailure(long userId, long submissionId) {
        Submission attempt = submissions.requireSubmissionAccess(submissionId, userId, "STUDENT");
        if (!AiContext.FAILURES.contains(attempt.getStatus())) throw new ApiException(404, "此提交没有错题分析");
        requireVisibleProblem(userId, attempt.getProblemId());
        return attempt;
    }

    Problem requireVisibleProblem(long userId, long id) {
        var problem = problems.findById(id);
        if (problem == null || !("public".equals(problem.getVisibility()) || "class".equals(problem.getVisibility())
                && mistakes.classAssignment(userId, id) != null)) {
            throw new ApiException(404, "题目不存在");
        }
        return problem;
    }

    private Analysis toAnalysis(long userId, AiAnalysisStore.Job job) {
        int limit = settings.studentQuota();
        int remaining = Math.max(0, limit - store.studentUsedCalls(userId, settings));
        if (job == null) {
            return new Analysis("NOT_REQUESTED", settings.available(), null, null, null, List.of(), null, remaining, limit);
        }
        if (!"READY".equals(job.state())) {
            return new Analysis(job.state(), settings.available(), job.failureCode(), null, null, List.of(), null, remaining, limit);
        }
        try {
            var result = json.readTree(job.result());
            var recommendations = new ArrayList<Recommendation>();
            // 报告生成后权限可能变化。读取时重新检查每道推荐题，并只关联报告生成以来同一作业上下文的提交。
            for (var row : result.path("recommendations")) {
                long id = row.path("problemId").asLong();
                Long assignmentId = row.hasNonNull("assignmentId") ? row.get("assignmentId").asLong() : null;
                var candidate = problems.findById(id);
                if (candidate == null || !canOpenRecommendation(userId, candidate, assignmentId)) continue;
                var feedback = toAttempts(mistakes.feedback(userId, id, assignmentId, job.readyAt()));
                recommendations.add(new Recommendation(id, candidate.getTitle(), candidate.getDifficulty(),
                        assignmentId, row.path("reason").asText(), feedback));
            }
            return new Analysis("READY", settings.available(), null, result.get("analysis"),
                    result.get("knowledgeLabels"), recommendations, job.readyAt(), remaining, limit);
        } catch (JsonProcessingException e) {
            return new Analysis("UNAVAILABLE", settings.available(), "INVALID_REPORT", null, null, List.of(), null, remaining, limit);
        }
    }

    private boolean canOpenRecommendation(long userId, Problem candidate, Long assignmentId) {
        return assignmentId == null ? "public".equals(candidate.getVisibility())
                : Set.of("public", "class").contains(candidate.getVisibility())
                && mistakes.hasAssignment(userId, candidate.getId(), assignmentId) > 0;
    }

    private Mistake toMistake(MistakeMapper.Row row) {
        return new Mistake(row.problemId(), row.title(), row.assignmentId(), row.state(), row.latestAttemptId(),
                row.failedCount(), row.lastAttemptAt(), mistakes.knowledge(row.problemId()));
    }

    private List<Attempt> toAttempts(List<MistakeMapper.TimelineEntry> timeline) {
        return timeline.stream().map(row -> new Attempt(row.id(), row.assignmentId(), row.status(), row.practice(),
                row.createdAt(), row.timeUsedMs(), row.memoryKb(), row.analysisState() == null
                ? "NOT_REQUESTED" : row.analysisState())).toList();
    }

    private static long offset(int page, int pageSize) {
        if (page < 1 || pageSize < 1 || pageSize > 100) throw new ApiException(400, "页码或每页条数无效");
        return (page - 1L) * pageSize;
    }
}
