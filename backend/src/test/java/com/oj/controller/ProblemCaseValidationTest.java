package com.oj.controller;

import com.oj.dto.ApiDtos.HiddenCaseRequest;
import com.oj.dto.ApiDtos.SampleRequest;
import jakarta.validation.Validation;
import jakarta.validation.Validator;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

class ProblemCaseValidationTest {
    private final Validator validator = Validation.buildDefaultValidatorFactory().getValidator();

    @Test
    void acceptsLargeHiddenInputButRetainsBoundaries() {
        assertTrue(validator.validate(new HiddenCaseRequest("x".repeat(500_000), "0")).isEmpty());
        assertFalse(validator.validate(new HiddenCaseRequest("x".repeat(500_001), "0")).isEmpty());
        assertFalse(validator.validate(new HiddenCaseRequest("0", "x".repeat(10_001))).isEmpty());
        assertFalse(validator.validate(new SampleRequest("x".repeat(10_001), "0", null)).isEmpty());
    }
}
