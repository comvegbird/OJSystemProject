package com.oj.judge.dto;

public record StartResult(
        Long jobId,
        Long submissionId,
        String executionToken,
        String status,
        Integer leaseSeconds
) {
}
