package com.oj.controller;

import com.oj.service.JudgeService;
import org.junit.jupiter.api.Test;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.Mockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

/**
 * 内部判题接口控制器测试：校验启动时的令牌保护与隐藏用例访问控制。
 */
class InternalJudgeControllerTest {
    private static final String TOKEN = "test-only-judge-token-0123456789-abcdef";

    /** 使用公开开发默认令牌或空令牌启动控制器时应抛出异常。 */
    @Test
    void rejectsThePublishedDevelopmentDefaultAtStartup() {
        JudgeService service = mock(JudgeService.class);
        assertThrows(IllegalStateException.class, () -> new InternalJudgeController(service, "oj-dev-judge-token"));
        assertThrows(IllegalStateException.class, () -> new InternalJudgeController(service, ""));
    }

    /** 未携带或携带错误令牌读取隐藏用例时返回 403 且不泄露数据，仅配置的 Worker 令牌可读。 */
    @Test
    void onlyTheConfiguredWorkerTokenCanReadHiddenCases() throws Exception {
        JudgeService service = mock(JudgeService.class);
        when(service.jobData(1L)).thenReturn(Map.of("testCases", "private-marker"));
        MockMvc mvc = MockMvcBuilders.standaloneSetup(new InternalJudgeController(service, TOKEN))
                .setControllerAdvice(new GlobalExceptionHandler()).build();

        mvc.perform(get("/api/internal/judge/jobs/1"))
                .andExpect(status().isForbidden()).andExpect(content().string(org.hamcrest.Matchers.not(
                        org.hamcrest.Matchers.containsString("private-marker"))));
        mvc.perform(get("/api/internal/judge/jobs/1").header("X-Judge-Token", "oj-dev-judge-token"))
                .andExpect(status().isForbidden()).andExpect(content().string(org.hamcrest.Matchers.not(
                        org.hamcrest.Matchers.containsString("private-marker"))));
        verifyNoInteractions(service);
        mvc.perform(get("/api/internal/judge/jobs/1").header("X-Judge-Token", TOKEN))
                .andExpect(status().isOk()).andExpect(jsonPath("$.data.testCases").value("private-marker"));
        verify(service).jobData(1L);
    }
}
