package com.oj.service;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.oj.dto.ApiDtos.Page;
import com.oj.dto.SolutionDtos.*;
import com.oj.entity.Assignment;
import com.oj.entity.Problem;
import com.oj.entity.ReferenceSolution;
import com.oj.entity.ReferenceSolution.Revision;
import com.oj.mapper.ProblemMapper;
import com.oj.mapper.ReferenceSolutionMapper;
import com.oj.service.AuthService.ApiException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.time.ZoneOffset;
import java.time.temporal.ChronoUnit;
import java.util.List;
import java.util.Objects;

@Service
public class ReferenceSolutionService {
    private static final String TEACHER = "TEACHER";
    private static final String STUDENT = "STUDENT";
    private static final TypeReference<List<String>> TAGS = new TypeReference<>() {};

    private final ReferenceSolutionMapper solutions;
    private final ProblemMapper problems;
    private final ProblemService problemService;
    private final TeachingService teaching;
    private final SubmissionService submissions;
    private final ObjectMapper json;

    public ReferenceSolutionService(ReferenceSolutionMapper solutions, ProblemMapper problems,
                                    ProblemService problemService, TeachingService teaching,
                                    SubmissionService submissions, ObjectMapper json) {
        this.solutions = solutions;
        this.problems = problems;
        this.problemService = problemService;
        this.teaching = teaching;
        this.submissions = submissions;
        this.json = json;
    }

    @Transactional(readOnly = true)
    public Page<Candidate> candidates(Long assignmentId, Long problemId, Long teacherId, int page, int size) {
        teaching.requireAssignmentManagement(assignmentId, teacherId, TEACHER);
        teaching.requireProblemInAssignment(assignmentId, problemId);
        var result = submissions.listForStaff(teacherId, TEACHER, assignmentId, page, size,
                "AC", problemId, null, null);
        return new Page<>(result.items().stream().map(s -> new Candidate(s.id(), s.userId(), s.displayName(),
                s.language(), s.status(), s.timeUsedMs(), s.memoryKb(), s.createdAt(), "UNCONFIRMED")).toList(),
                page, size, result.total());
    }

    @Transactional
    public ManagedDetail create(WriteRequest request, Long teacherId) {
        if (request.problemId() == null || request.expectedRevision() != null) {
            throw new ApiException(400, "创建题解须指定题目");
        }
        requireManagedScope(request.problemId(), request.assignmentId(), teacherId);
        var solution = new ReferenceSolution();
        solution.setProblemId(request.problemId());
        solution.setAssignmentId(request.assignmentId());
        solution.setOwnerTeacherId(teacherId);
        validateSource(solution, request.sourceSubmissionId(), teacherId);
        solutions.insert(solution);
        saveRevision(solution.getId(), 1, request, request.sourceSubmissionId());
        return managedDetail(solutions.find(solution.getId()), null);
    }

    @Transactional
    public ManagedDetail update(Long id, WriteRequest request, Long teacherId) {
        if (request.expectedRevision() == null || request.problemId() != null || request.assignmentId() != null) {
            throw new ApiException(400, "修改题解须指定预期版本，题目和作业作用域固定");
        }
        ReferenceSolution solution = requireOwner(solutions.lock(id), teacherId);
        requireManagedScope(solution.getProblemId(), solution.getAssignmentId(), teacherId);
        if (solution.getLatestRevision() != request.expectedRevision()) {
            throw new ApiException(409, "题解已有新版本，请重新读取后编辑");
        }
        Long sourceId = request.sourceSubmissionId();
        if (sourceId == null) {
            sourceId = requireRevision(solution, solution.getLatestRevision()).getSourceSubmissionId();
        }
        validateSource(solution, sourceId, teacherId);
        // 编辑只追加版本，学生仍然看到上次发布的版本。
        int revision = solution.getLatestRevision() + 1;
        saveRevision(id, revision, request, sourceId);
        solutions.advance(id, revision);
        solution.setLatestRevision(revision);
        return managedDetail(solution, null);
    }

    @Transactional
    public ManagedDetail publish(Long id, PublishRequest request, Long teacherId) {
        ReferenceSolution solution = requireOwner(solutions.lock(id), teacherId);
        Long assignmentId = solution.getAssignmentId();
        Assignment assignment = requireManagedScope(solution.getProblemId(), assignmentId, teacherId);
        Problem problem = problems.findById(solution.getProblemId());
        if (assignmentId == null && !"public".equals(problem.getVisibility())
                || assignmentId != null && (!"class".equals(problem.getVisibility()) || assignment.getDeadline() == null)) {
            throw new ApiException(409, "题目范围不可发布：班级题解须关联有截止时间的已发布作业");
        }
        if ("PUBLISHED".equals(solution.getState()) && request.revision().equals(solution.getPublishedRevisionId())) {
            return managedDetail(solution, request.revision());
        }
        // 候选提交仅供备课参考，关联学生提交的版本在授权确认前不能发布。
        Revision content = requireRevision(solution, request.revision());
        if (content.getSourceSubmissionId() != null) {
            throw new ApiException(409, "学生提交的题解发布授权尚未确认");
        }
        if (Kind.ACCEPTED_REFERENCE.name().equals(content.getKind())) {
            throw new ApiException(409, "通过型题解需要该版本代码的正式 AC 证据");
        }
        LocalDateTime now = now();
        LocalDateTime available = request.availableFrom() == null ? now : request.availableFrom();
        if (available.getYear() < 1000 || available.getYear() > 9999) {
            throw new ApiException(400, "开放时间超出支持的范围");
        }
        if (assignment != null && available.isBefore(assignment.getDeadline())) {
            // 班级题解最早在作业截止时开放，即使教师设置了更早的时间。
            available = assignment.getDeadline();
        }
        solutions.publish(id, request.revision(), available.truncatedTo(ChronoUnit.MILLIS), now);
        return managedDetail(solutions.find(id), request.revision());
    }

    @Transactional
    public void withdraw(Long id, Long teacherId) {
        requireOwner(solutions.lock(id), teacherId);
        solutions.withdraw(id);
    }

    @Transactional(readOnly = true)
    public Page<ManagedSummary> listOwned(Long problemId, Long assignmentId, Long teacherId, int page, int size) {
        requireManagedScope(problemId, assignmentId, teacherId);
        long offset = ProblemService.pageOffset(page, size);
        return new Page<>(solutions.listOwned(teacherId, problemId, assignmentId, offset, size),
                page, size, solutions.countOwned(teacherId, problemId, assignmentId));
    }

    @Transactional(readOnly = true)
    public ManagedDetail managed(Long id, Integer revision, Long teacherId) {
        return managedDetail(requireOwner(solutions.find(id), teacherId), revision);
    }

    @Transactional(readOnly = true)
    public Page<Summary> published(Long problemId, Long assignmentId, Long studentId,
                                   String strategy, String tag, int page, int size) {
        long offset = ProblemService.pageOffset(page, size);
        strategy = filter(strategy, 100);
        tag = filter(tag, 48);
        LocalDateTime now = now();
        if (!isOpenScope(problemId, assignmentId, studentId, now)) return new Page<>(List.of(), page, size, 0);
        List<Summary> items = solutions.listPublished(problemId, assignmentId, now, strategy, tag, offset, size)
                .stream().map(this::summary).toList();
        return new Page<>(items, page, size, solutions.countPublished(problemId, assignmentId, now, strategy, tag));
    }

    @Transactional(readOnly = true)
    public Detail publishedDetail(Long id, Long assignmentId, Long studentId) {
        ReferenceSolution solution = solutions.find(id);
        LocalDateTime now = now();
        // 直接访问详情也要核对作业范围和开放条件，防止绕过列表筛选。
        if (solution == null || !Objects.equals(solution.getAssignmentId(), assignmentId)
                || !isOpenScope(solution.getProblemId(), assignmentId, studentId, now)) {
            throw missing();
        }
        Revision revision = solutions.findPublished(id, solution.getProblemId(), assignmentId, now);
        if (revision == null) throw missing();
        return new Detail(summary(revision), solution.getProblemId(), revision.getApproach(), revision.getLanguage(),
                revision.getReferenceCode(), revision.getTeacherComment());
    }

    private Assignment requireManagedScope(Long problemId, Long assignmentId, Long teacherId) {
        if (assignmentId == null) {
            problemService.requireManagedProblem(problems.findById(problemId), teacherId, TEACHER);
            return null;
        }
        Assignment assignment = teaching.requireAssignmentAccess(assignmentId, teacherId, TEACHER);
        teaching.requireProblemInAssignment(assignmentId, problemId);
        if ("DRAFT".equals(assignment.getStatus())) throw new ApiException(409, "请先发布作业");
        return assignment;
    }

    private boolean isOpenScope(Long problemId, Long assignmentId, Long studentId, LocalDateTime now) {
        try {
            if (assignmentId == null) {
                problemService.requireVisibleProblem(problemId, studentId, STUDENT);
                return true;
            }
            Assignment assignment = teaching.requireAssignmentAccess(assignmentId, studentId, STUDENT);
            Problem problem = teaching.requireVisibleAssignmentProblem(assignmentId, problemId, STUDENT);
            return "class".equals(problem.getVisibility()) && assignment.getDeadline() != null
                    && !assignment.getDeadline().isAfter(now);
        } catch (ApiException e) {
            if (e.getStatus() == 403 || e.getStatus() == 404) throw missing();
            throw e;
        }
    }

    private void validateSource(ReferenceSolution solution, Long sourceId, Long teacherId) {
        if (sourceId == null) return;
        if (solution.getAssignmentId() == null) throw new ApiException(400, "来源须为同题正式作业的 AC 提交");
        var submission = submissions.requireSubmissionAccess(sourceId, teacherId, TEACHER);
        if (!solution.getAssignmentId().equals(submission.getAssignmentId())
                || !solution.getProblemId().equals(submission.getProblemId())
                || !Boolean.FALSE.equals(submission.getIsPractice()) || !"AC".equals(submission.getStatus())) {
            throw new ApiException(400, "来源须为同题正式作业的 AC 提交");
        }
    }

    private void saveRevision(Long id, int version, WriteRequest request, Long sourceId) {
        var revision = new Revision();
        revision.setSolutionId(id);
        revision.setRevision(version);
        revision.setKind(request.kind().name());
        revision.setTitle(request.title().strip());
        revision.setStrategy(request.strategy().strip());
        revision.setApproach(request.approach().strip());
        revision.setTimeComplexity(request.timeComplexity().strip());
        revision.setSpaceComplexity(request.spaceComplexity().strip());
        String language = LanguageSupport.normalizeOrNull(request.language());
        if (language == null) throw new ApiException(400, LanguageSupport.INVALID_MESSAGE);
        revision.setLanguage(language);
        revision.setReferenceCode(request.referenceCode());
        revision.setTeacherComment(request.teacherComment());
        revision.setSourceSubmissionId(sourceId);
        revision.setCreatedAt(now());
        solutions.insertRevision(revision);
        List<String> tags = request.tags() == null ? List.of() : request.tags().stream().map(String::strip).distinct().toList();
        if (!tags.isEmpty()) solutions.insertTags(id, version, tags);
    }

    private ManagedDetail managedDetail(ReferenceSolution s, Integer requested) {
        Revision latest = requireRevision(s, s.getLatestRevision());
        Revision selected = requested == null || requested == s.getLatestRevision() ? latest : requireRevision(s, requested);
        var meta = new ManagedSummary(s.getId(), latest.getTitle(), latest.getStrategy(), s.getState(),
                s.getLatestRevision(), s.getPublishedRevisionId(), s.getAvailableFrom());
        var content = new Content(Kind.valueOf(selected.getKind()), selected.getTitle(), selected.getStrategy(),
                selected.getApproach(), selected.getTimeComplexity(), selected.getSpaceComplexity(), selected.getLanguage(),
                selected.getReferenceCode(), selected.getTeacherComment(), tags(selected), selected.getSourceSubmissionId());
        return new ManagedDetail(s.getProblemId(), s.getAssignmentId(), meta, content, selected.getRevision(),
                solutions.listVersions(s.getId()));
    }

    private Summary summary(Revision r) {
        return new Summary(r.getSolutionId(), r.getRevision(), r.getTitle(), r.getStrategy(), r.getTimeComplexity(),
                r.getSpaceComplexity(), r.getKind(), tags(r), r.getAvailableFrom());
    }

    private List<String> tags(Revision revision) {
        if (revision.getTagsJson() == null) return List.of();
        try {
            return json.readValue(revision.getTagsJson(), TAGS).stream().sorted().toList();
        } catch (JsonProcessingException e) {
            throw new IllegalStateException("Invalid stored solution tags", e);
        }
    }

    private Revision requireRevision(ReferenceSolution solution, int revision) {
        Revision result = solutions.findRevision(solution.getId(), revision);
        if (result == null) throw missing();
        return result;
    }

    private ReferenceSolution requireOwner(ReferenceSolution solution, Long teacherId) {
        if (solution == null || !solution.getOwnerTeacherId().equals(teacherId)) throw missing();
        return solution;
    }

    private String filter(String value, int maxLength) {
        if (value == null || value.isBlank()) return null;
        if (value.length() > maxLength) throw new ApiException(400, "筛选条件过长");
        return value.strip();
    }

    private static LocalDateTime now() {
        return LocalDateTime.now(ZoneOffset.UTC).truncatedTo(ChronoUnit.MILLIS);
    }

    private static ApiException missing() {
        return new ApiException(404, "题解不存在");
    }
}
