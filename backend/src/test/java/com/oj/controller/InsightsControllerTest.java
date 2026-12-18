package com.oj.controller;

import com.oj.ai.TeachingReview;
import com.oj.service.ClassShowcase;
import com.oj.service.TeachingInsights;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.security.core.Authentication;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

import java.util.List;
import java.util.Map;

import static org.mockito.Mockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

/**
 * 学情分析接口控制器测试：验证教师身份解析、默认/筛选参数透传及统一响应结构。
 */
class InsightsControllerTest {
    private final TeachingInsights insights = mock(TeachingInsights.class);
    private final Authentication auth = mock(Authentication.class);
    private MockMvc mvc;

    /** 构造仅加载学情控制器的 MockMvc，并模拟当前登录教师 ID 为 7。 */
    @BeforeEach
    void configure() {
        when(auth.getName()).thenReturn("7");
        mvc = MockMvcBuilders.standaloneSetup(new InsightsController(
                insights, mock(ClassShowcase.class), mock(TeachingReview.class))).build();
    }

    /** 未传筛选参数时按默认范围（0,0,""）查询，并返回 code=0 的标准包裹数据。 */
    @Test
    void analyticsUsesDefaultScopeAndReturnsStandardEnvelope() throws Exception {
        when(insights.analytics(7L, 0L, 0L, "")).thenReturn(Map.of(
                "questions", List.of(Map.of("problemId", 11L, "classId", 3L)),
                "trend", List.of(Map.of("day", "2026-12-15", "submissions", 2L, "accepted", 1L)),
                "samples", List.of(Map.of("problemId", 11L, "classId", 3L, "ms", 42))));

        mvc.perform(get("/api/teaching/analytics").principal(auth))
                .andExpect(status().isOk()).andExpect(jsonPath("$.code").value(0))
                .andExpect(jsonPath("$.data.questions[0].problemId").value(11))
                .andExpect(jsonPath("$.data.questions[0].classId").value(3))
                .andExpect(jsonPath("$.data.trend[0].day").value("2026-12-15"))
                .andExpect(jsonPath("$.data.trend[0].submissions").value(2))
                .andExpect(jsonPath("$.data.trend[0].accepted").value(1));
        verify(insights).analytics(7L, 0L, 0L, "");
    }

    /** 显式传入班级、课程与作业任务参数时，应原样透传给学情服务。 */
    @Test
    void analyticsPassesSelectedScopeAndTask() throws Exception {
        when(insights.analytics(7L, 3L, 4L, "同名作业")).thenReturn(Map.of(
                "questions", List.of(), "trend", List.of(), "samples", List.of()));

        mvc.perform(get("/api/teaching/analytics").principal(auth)
                        .queryParam("classId", "3").queryParam("courseId", "4")
                        .queryParam("task", "同名作业"))
                .andExpect(status().isOk()).andExpect(jsonPath("$.code").value(0));
        verify(insights).analytics(7L, 3L, 4L, "同名作业");
    }
}
