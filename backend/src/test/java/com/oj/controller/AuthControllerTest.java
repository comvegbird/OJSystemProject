package com.oj.controller;

import com.oj.dto.ApiDtos.LoginData;
import com.oj.dto.ApiDtos.LoginRequest;
import com.oj.dto.ApiDtos.UserDto;
import com.oj.service.AuthService;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

import static org.mockito.Mockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

/**
 * 认证控制器测试：使用 MockMvc 校验登录响应结构、参数校验与异常响应。
 */
class AuthControllerTest {
    private final AuthService service = mock(AuthService.class);
    private MockMvc mvc;

    /** 初始化仅加载认证控制器和全局异常处理的 MockMvc。 */
    @BeforeEach
    void configure() {
        mvc = MockMvcBuilders.standaloneSetup(new AuthController(service))
                .setControllerAdvice(new GlobalExceptionHandler()).build();
    }

    /** 登录成功时返回 code=0 的标准响应结构，并包含用户角色信息。 */
    @Test
    void loginReturnsStandardEnvelope() throws Exception {
        when(service.login(new LoginRequest("learner", "password")))
                .thenReturn(new LoginData("unit-token", "Bearer", 60,
                        new UserDto(6L, "learner", "Learner", "STUDENT", "ACTIVE")));
        mvc.perform(post("/api/auth/login").contentType("application/json")
                        .content("{\"username\":\"learner\",\"password\":\"password\"}"))
                .andExpect(status().isOk()).andExpect(jsonPath("$.code").value(0))
                .andExpect(jsonPath("$.data.user.role").value("STUDENT"));
    }

    /** 用户名为空白时应在调用认证服务前直接返回 400。 */
    @Test
    void blankCredentialsAreRejectedBeforeServiceInvocation() throws Exception {
        mvc.perform(post("/api/auth/login").contentType("application/json").content("{\"username\":\" \"}"))
                .andExpect(status().isBadRequest()).andExpect(jsonPath("$.code").value(400));
        verifyNoInteractions(service);
    }

    /** 非法 JSON 请求体应返回 400 和统一错误码。 */
    @Test
    void malformedJsonUsesBadRequestEnvelope() throws Exception {
        mvc.perform(post("/api/auth/login").contentType("application/json").content("{"))
                .andExpect(status().isBadRequest()).andExpect(jsonPath("$.code").value(400));
        verifyNoInteractions(service);
    }
}
