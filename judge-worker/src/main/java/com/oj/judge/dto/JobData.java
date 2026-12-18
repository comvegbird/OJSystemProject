package com.oj.judge.dto;

import java.util.List;

public record JobData(
        Long jobId,
        Long submissionId,
        Long problemId,
        String problemTitle,
        String language,
        String code,
        Integer timeLimitMs,
        Integer memoryLimitKb,
        List<TestCase> testCases
) {
    public record TestCase(
            Integer caseNo,
            String input,
            String expectedOutput,
            Boolean isHidden
    ) {
    }
}
