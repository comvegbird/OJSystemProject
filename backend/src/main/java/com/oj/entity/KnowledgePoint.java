package com.oj.entity;

import lombok.Data;
import java.time.LocalDateTime;

@Data
public class KnowledgePoint {
    private Long id;
    private Long chapterId;
    private String title;
    private String description;
    private LocalDateTime createdAt;
}
