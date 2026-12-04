package com.oj.entity;

import lombok.Data;
import java.time.LocalDateTime;

@Data
public class JudgeJob {
    private Long id;
    private Long submissionId;
    private String status;
    private Long version;
    private String executionToken;
    private LocalDateTime leaseUntil;
    private Integer retryCount;
    private LocalDateTime createdAt;
    private LocalDateTime updatedAt;
}
