package com.oj.entity;

import lombok.Data;
import java.time.LocalDateTime;

@Data
public class Submission {
    private Long id;
    private Long userId;
    private Long problemId;
    private Long assignmentId;
    private Boolean isPractice;
    private String language;
    private String code;
    private String status;
    private Integer timeUsedMs;
    private Integer memoryKb;
    private String sampleResults;
    private String errorMessage;
    private LocalDateTime createdAt;
    private LocalDateTime startedAt;
    private LocalDateTime finishedAt;
    private LocalDateTime updatedAt;
}
