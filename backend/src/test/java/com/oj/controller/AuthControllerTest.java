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

class AuthControllerTest {
    private final AuthService service = mock(AuthService.class);
    private MockMvc mvc;

    @BeforeEach
    void configure() {
        mvc = MockMvcBuilders.standaloneSetup(new AuthController(service))
                .setControllerAdvice(new GlobalExceptionHandler()).build();
    }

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

    @Test
    void blankCredentialsAreRejectedBeforeServiceInvocation() throws Exception {
        mvc.perform(post("/api/auth/login").contentType("application/json").content("{\"username\":\" \"}"))
                .andExpect(status().isBadRequest()).andExpect(jsonPath("$.code").value(400));
        verifyNoInteractions(service);
    }

    @Test
    void malformedJsonUsesBadRequestEnvelope() throws Exception {
        mvc.perform(post("/api/auth/login").contentType("application/json").content("{"))
                .andExpect(status().isBadRequest()).andExpect(jsonPath("$.code").value(400));
        verifyNoInteractions(service);
    }
}
