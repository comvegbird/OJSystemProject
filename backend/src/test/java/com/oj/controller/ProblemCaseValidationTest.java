package com.oj.controller;

import com.oj.dto.ApiDtos.HiddenCaseRequest;
import com.oj.dto.ApiDtos.SampleRequest;
import jakarta.validation.Validation;
import jakarta.validation.Validator;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/**
 * 题目样例与隐藏用例参数校验测试。
 */
class ProblemCaseValidationTest {
    private final Validator validator = Validation.buildDefaultValidatorFactory().getValidator();

    /** 隐藏用例输入上限为 500000，隐藏/样例输出及样例输入上限为 10000。 */
    @Test
    void acceptsLargeHiddenInputButRetainsBoundaries() {
        assertTrue(validator.validate(new HiddenCaseRequest("x".repeat(500_000), "0")).isEmpty());
        assertFalse(validator.validate(new HiddenCaseRequest("x".repeat(500_001), "0")).isEmpty());
        assertFalse(validator.validate(new HiddenCaseRequest("0", "x".repeat(10_001))).isEmpty());
        assertFalse(validator.validate(new SampleRequest("x".repeat(10_001), "0", null)).isEmpty());
    }
}
