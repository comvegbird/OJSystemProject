package com.oj.judge.dto;

public record ResultRequest(
        Long jobId,
        String executionToken,
        String status,
        Integer timeUsedMs,
        Integer memoryKb,
        String sampleResults,
        String errorMessage,
        String diagnostics
) {
}
