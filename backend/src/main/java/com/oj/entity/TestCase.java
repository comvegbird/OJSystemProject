package com.oj.entity;

import lombok.Data;

@Data
public class TestCase {
    private Long id;
    private Long problemId;
    private Integer caseNo;
    private String inputData;
    private String expectedOutput;
    private Boolean isHidden;
    private String explanation;
}
