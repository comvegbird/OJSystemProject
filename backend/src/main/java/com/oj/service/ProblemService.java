package com.oj.service;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.oj.dto.ApiDtos.*;
import com.oj.entity.Problem;
import com.oj.entity.TestCase;
import com.oj.entity.User;
import com.oj.mapper.ProblemMapper;
import com.oj.mapper.TestCaseMapper;
import com.oj.mapper.UserMapper;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.List;

@Service
public class ProblemService {
    private final ProblemMapper problemMapper;
    private final TestCaseMapper testCaseMapper;
    private final UserMapper userMapper;
    private final ObjectMapper objectMapper;

    public ProblemService(ProblemMapper problemMapper, TestCaseMapper testCaseMapper,
                          UserMapper userMapper, ObjectMapper objectMapper) {
        this.problemMapper = problemMapper;
        this.testCaseMapper = testCaseMapper;
        this.userMapper = userMapper;
        this.objectMapper = objectMapper;
    }

    @Transactional
    public ProblemDto create(ProblemCreateRequest request, Long userId, String role) {
        Problem problem = new Problem();
        problem.setTitle(request.title().trim());
        problem.setStatement(request.statement().trim());
        problem.setDifficulty(request.difficulty() == null ? 1 : request.difficulty());
        problem.setTags(writeTags(request.tags() == null ? List.of() : request.tags()));
        problem.setVisibility(request.visibility() == null ? "public" : request.visibility());
        problem.setTimeLimitMs(request.timeLimitMs() == null ? 1000 : request.timeLimitMs());
        problem.setMemoryLimitKb(request.memoryLimitKb() == null ? 65536 : request.memoryLimitKb());
        problem.setCreatedBy(userId);
        problem.setCreatedAt(LocalDateTime.now());
        problemMapper.insert(problem);

        int caseNo = 1;
        for (SampleRequest sample : request.samples()) {
            testCaseMapper.insert(newTestCase(problem.getId(), caseNo++, sample.input(), sample.output(), false, sample.explanation()));
        }
        if (request.hiddenTestCases() != null) {
            for (HiddenCaseRequest hidden : request.hiddenTestCases()) {
                testCaseMapper.insert(newTestCase(problem.getId(), caseNo++, hidden.input(), hidden.output(), true, null));
            }
        }
        return detail(problem.getId(), userId, role);
    }

    public Page<ProblemDto> list(Long userId, String role, String keyword, Integer difficulty, String tag,
                                 Long chapterId, Long knowledgePointId, int page, int pageSize) {
        long offset = pageOffset(page, pageSize);
        List<Problem> problems = problemMapper.search(role, userId, keyword, difficulty, tag, chapterId, knowledgePointId, offset, pageSize);
        long total = problemMapper.count(role, userId, keyword, difficulty, tag, chapterId, knowledgePointId);
        List<ProblemDto> items = problems.stream().map(p -> new ProblemDto(
                p.getId(), p.getTitle(), null, p.getDifficulty(), readTags(p.getTags()), p.getVisibility(),
                p.getTimeLimitMs(), p.getMemoryLimitKb(), p.getCreatedAt(),
                canManage(role, userId, p), List.of(), null, null)).toList();
        return new Page<>(items, page, pageSize, total);
    }

    public ProblemDto detail(Long id, Long userId, String role) {
        Problem problem = problemMapper.findById(id);
        if (problem == null) throw new AuthService.ApiException(404, "题目不存在");
        if ("STUDENT".equals(role) && !"public".equals(problem.getVisibility())) {
            throw new AuthService.ApiException(404, "题目不存在");
        }
        return detail(problem, userId, role);
    }

    ProblemDto detail(Problem problem, Long userId, String role) {
        List<TestCase> cases = testCaseMapper.findByProblemId(problem.getId());
        List<SampleDto> samples = cases.stream().filter(c -> !c.getIsHidden())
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
        try { return objectMapper.writeValueAsString(tags); }
        catch (Exception e) { return "[]"; }
    }

    private List<String> readTags(String json) {
        try { return objectMapper.readValue(json, new TypeReference<List<String>>() {}); }
        catch (Exception e) { return List.of(); }
    }
}
