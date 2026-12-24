package com.oj.service;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.oj.dto.ApiDtos.*;
import com.oj.entity.Problem;
import com.oj.entity.TestCase;
import com.oj.entity.User;
import com.oj.mapper.ProblemMapper;
import com.oj.mapper.SubmissionMapper;
import com.oj.mapper.TestCaseMapper;
import com.oj.mapper.UserMapper;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.time.ZoneOffset;
import java.util.List;

@Service
public class ProblemService {
    private final ProblemMapper problemMapper;
    private final TestCaseMapper testCaseMapper;
    private final UserMapper userMapper;
    private final ObjectMapper objectMapper;
    private final SubmissionMapper submissionMapper;

    public ProblemService(ProblemMapper problemMapper, TestCaseMapper testCaseMapper,
                          UserMapper userMapper, ObjectMapper objectMapper, SubmissionMapper submissionMapper) {
        this.problemMapper = problemMapper;
        this.testCaseMapper = testCaseMapper;
        this.userMapper = userMapper;
        this.objectMapper = objectMapper;
        this.submissionMapper = submissionMapper;
    }

    @Transactional
    public ProblemDto create(ProblemCreateRequest request, Long userId, String role) {
        Problem problem = new Problem();
        problem.setTitle(request.title().trim());
        problem.setStatement(request.statement().trim());
        problem.setDifficulty(request.difficulty() == null ? 1 : request.difficulty());
        problem.setTags(writeTags(request.tags()));
        problem.setVisibility(request.visibility() == null ? "public" : request.visibility());
        problem.setTimeLimitMs(request.timeLimitMs() == null ? 1000 : request.timeLimitMs());
        problem.setMemoryLimitKb(request.memoryLimitKb() == null ? 65536 : request.memoryLimitKb());
        problem.setCreatedBy(userId);
        problem.setCreatedAt(LocalDateTime.now(ZoneOffset.UTC));
        problemMapper.insert(problem);

        insertCases(problem.getId(), request.samples(), request.hiddenTestCases());
        return detail(problem.getId(), userId, role);
    }

    @Transactional
    public ProblemDto update(Long id, ProblemUpdateRequest request, Long userId, String role) {
        Problem problem = requireManagedProblem(problemMapper.lockProblem(id), userId, role);
        if ((request.timeLimitMs() != null && !request.timeLimitMs().equals(problem.getTimeLimitMs()))
                || (request.memoryLimitKb() != null && !request.memoryLimitKb().equals(problem.getMemoryLimitKb()))) {
            requireUnusedProblem(id);
        }
        if (request.title() != null) problem.setTitle(nonBlank(request.title(), "标题不能为空"));
        if (request.statement() != null) problem.setStatement(nonBlank(request.statement(), "题面不能为空"));
        if (request.difficulty() != null) problem.setDifficulty(request.difficulty());
        if (request.tags() != null) problem.setTags(writeTags(request.tags()));
        if (request.visibility() != null) problem.setVisibility(request.visibility());
        if (request.timeLimitMs() != null) problem.setTimeLimitMs(request.timeLimitMs());
        if (request.memoryLimitKb() != null) problem.setMemoryLimitKb(request.memoryLimitKb());
        problemMapper.update(problem);
        return detail(problem, userId, role);
    }

    @Transactional
    public ProblemDto replaceTestCases(Long id, ProblemTestCasesRequest request, Long userId, String role) {
        Problem problem = requireManagedProblem(problemMapper.lockProblem(id), userId, role);
        requireUnusedProblem(id);
        testCaseMapper.deleteByProblemId(id);
        insertCases(id, request.samples(), request.hiddenTestCases());
        return detail(problem, userId, role);
    }

    Problem requireManagedProblem(Problem problem, Long userId, String role) {
        if (problem == null) throw new AuthService.ApiException(404, "题目不存在");
        if (!canManage(role, userId, problem)) throw new AuthService.ApiException(403, "无权管理该题目");
        return problem;
    }

    private void requireUnusedProblem(Long id) {
        if (submissionMapper.countByProblem(id) > 0) {
            throw new AuthService.ApiException(409, "题目已有提交，请为新的测试配置创建新题");
        }
    }

    private String nonBlank(String value, String message) {
        if (value.isBlank()) throw new AuthService.ApiException(400, message);
        return value.trim();
    }

    private void insertCases(Long id, List<SampleRequest> samples, List<HiddenCaseRequest> hiddenCases) {
        int caseNo = 1;
        for (SampleRequest sample : samples) {
            testCaseMapper.insert(newTestCase(id, caseNo++, sample.input(), sample.output(), false, sample.explanation()));
        }
        if (hiddenCases != null) {
            for (HiddenCaseRequest hidden : hiddenCases) {
                testCaseMapper.insert(newTestCase(id, caseNo++, hidden.input(), hidden.output(), true, null));
            }
        }
    }

    public Page<ProblemDto> list(Long userId, String role, String keyword, Integer difficulty, String tag,
                                 Long chapterId, Long knowledgePointId, int page, int pageSize) {
        return list(userId, role, keyword, difficulty, tag, chapterId, knowledgePointId, page, pageSize, null);
    }

    public Page<ProblemDto> list(Long userId, String role, String keyword, Integer difficulty, String tag,
                                 Long chapterId, Long knowledgePointId, int page, int pageSize, String visibility) {
        long offset = pageOffset(page, pageSize);
        List<Problem> problems = problemMapper.search(role, userId, keyword, difficulty, tag, visibility, chapterId, knowledgePointId, offset, pageSize);
        long total = problemMapper.count(role, userId, keyword, difficulty, tag, visibility, chapterId, knowledgePointId);
        List<ProblemDto> items = problems.stream().map(p -> new ProblemDto(
                p.getId(), p.getTitle(), null, p.getDifficulty(), readTags(p.getTags()), p.getVisibility(),
                p.getTimeLimitMs(), p.getMemoryLimitKb(), p.getCreatedAt(),
                canManage(role, userId, p), List.of(), null, null)).toList();
        return new Page<>(items, page, pageSize, total);
    }

    public ProblemDto detail(Long id, Long userId, String role) {
        return detail(requireVisibleProblem(id, userId, role), userId, role);
    }

    Problem requireVisibleProblem(Long id, Long userId, String role) {
        Problem problem = problemMapper.findById(id);
        if (problem == null) throw new AuthService.ApiException(404, "题目不存在");
        if (!"public".equals(problem.getVisibility()) && !canManage(role, userId, problem)) {
            throw new AuthService.ApiException(404, "题目不存在");
        }
        return problem;
    }

    ProblemDto detail(Problem problem, Long userId, String role) {
        List<TestCase> cases = testCaseMapper.findPublicByProblemId(problem.getId());
        List<SampleDto> samples = cases.stream()
                .map(c -> new SampleDto(c.getCaseNo(), c.getInputData(), c.getExpectedOutput(), c.getExplanation())).toList();
        User creator = userMapper.findById(problem.getCreatedBy());
        return new ProblemDto(problem.getId(), problem.getTitle(), problem.getStatement(), problem.getDifficulty(),
                readTags(problem.getTags()), problem.getVisibility(), problem.getTimeLimitMs(),
                problem.getMemoryLimitKb(), problem.getCreatedAt(), canManage(role, userId, problem),
                samples, canManage(role, userId, problem) ? testCaseMapper.countHidden(problem.getId()) : null,
                new CreatorDto(creator.getId(), creator.getDisplayName()));
    }

    static long pageOffset(int page, int pageSize) {
        if (page < 1 || pageSize < 1 || pageSize > 100) {
            throw new AuthService.ApiException(400, "页码须为正数，每页条数须在 1 至 100 之间");
        }
        return (page - 1L) * pageSize;
    }

    private TestCase newTestCase(Long problemId, int caseNo, String input, String output, boolean hidden, String explanation) {
        TestCase tc = new TestCase();
        tc.setProblemId(problemId);
        tc.setCaseNo(caseNo);
        tc.setInputData(input);
        tc.setExpectedOutput(output);
        tc.setIsHidden(hidden);
        tc.setExplanation(explanation);
        return tc;
    }

    private boolean canManage(String role, Long userId, Problem problem) {
        return "ADMIN".equals(role) || ("TEACHER".equals(role) && problem.getCreatedBy().equals(userId));
    }

    private String writeTags(List<String> tags) {
        List<String> normalized = tags == null ? List.of() : tags.stream().map(String::trim).distinct().toList();
        try { return objectMapper.writeValueAsString(normalized); }
        catch (Exception e) { return "[]"; }
    }

    private List<String> readTags(String json) {
        try { return objectMapper.readValue(json, new TypeReference<List<String>>() {}); }
        catch (Exception e) { return List.of(); }
    }
}
