package com.oj.entity;

import lombok.Data;
import java.time.LocalDateTime;

@Data
public class Assignment {
    private Long id;
    private Long classId;
    private Long chapterId;
    private String title;
    private String description;
    private String status;
    private LocalDateTime deadline;
    private Long createdBy;
    private LocalDateTime createdAt;
    private LocalDateTime updatedAt;
}
