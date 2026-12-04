package com.oj.entity;

import lombok.Data;
import java.time.LocalDateTime;

@Data
public class Course {
    private Long id;
    private String code;
    private String title;
    private String description;
    private Long teacherId;
    private LocalDateTime createdAt;
}
