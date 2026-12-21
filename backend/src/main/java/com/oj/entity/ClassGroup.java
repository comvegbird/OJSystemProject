package com.oj.entity;

import lombok.Data;
import java.time.LocalDateTime;

@Data
public class ClassGroup {
    private Long id;
    private Long courseId;
    private String name;
    private String description = "";
    private String semester = "";
    private String announcement;
    private boolean archived;
    private Long teacherId;
    private LocalDateTime createdAt;
}
