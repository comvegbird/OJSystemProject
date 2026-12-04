package com.oj.entity;

import lombok.Data;
import java.time.LocalDateTime;

@Data
public class ClassGroup {
    private Long id;
    private Long courseId;
    private String name;
    private Long teacherId;
    private LocalDateTime createdAt;
}
