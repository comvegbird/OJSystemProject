package com.oj.entity;

import lombok.Data;
import java.time.LocalDateTime;

@Data
public class Problem {
    private Long id;
    private String title;
    private String statement;
    private Integer difficulty;
    private String tags;
    private String visibility;
    private Integer timeLimitMs;
    private Integer memoryLimitKb;
    private Long createdBy;
    private LocalDateTime createdAt;
}
