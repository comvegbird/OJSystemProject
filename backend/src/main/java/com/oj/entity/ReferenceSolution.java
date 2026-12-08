package com.oj.entity;

import lombok.Data;

import java.time.LocalDateTime;

@Data
public class ReferenceSolution {
    private Long id;
    private Long problemId;
    private Long ownerTeacherId;
    private Long assignmentId;
    private String state;
    private int latestRevision;
    private Integer publishedRevisionId;
    private LocalDateTime availableFrom;
    private LocalDateTime publishedAt;

    @Data
    public static class Revision {
        private Long solutionId;
        private int revision;
        private String kind;
        private String title;
        private String strategy;
        private String approach;
        private String timeComplexity;
        private String spaceComplexity;
        private String language;
        private String referenceCode;
        private String teacherComment;
        private Long sourceSubmissionId;
        private LocalDateTime createdAt;
        private LocalDateTime availableFrom;
        private String tagsJson;
    }
}
