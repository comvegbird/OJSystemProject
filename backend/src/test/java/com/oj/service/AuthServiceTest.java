package com.oj.service;

import com.oj.dto.ApiDtos.LoginRequest;
import com.oj.entity.User;
import com.oj.mapper.UserMapper;
import com.oj.security.JwtService;
import org.junit.jupiter.api.Test;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;

import static org.assertj.core.api.Assertions.*;
import static org.mockito.Mockito.*;

/**
 * 认证服务测试：校验登录签发 JWT、错误密码拒绝和禁用账号拒绝。
 */
class AuthServiceTest {
    private final UserMapper users = mock(UserMapper.class);
    private final BCryptPasswordEncoder encoder = new BCryptPasswordEncoder(4);
    private final JwtService jwt = new JwtService("unit-test-only-signing-key-at-least-thirty-two-bytes", 20);
    private final AuthService service = new AuthService(users, encoder, jwt);

    /** 用户名去除首尾空格且密码正确时，应签发包含用户 ID 和角色的令牌。 */
    @Test
    void correctPasswordIssuesSignedToken() {
        when(users.findByUsername("learner")).thenReturn(user("ACTIVE"));
        var result = service.login(new LoginRequest(" learner ", "pass"));
        var claims = jwt.parse(result.token()).getPayload();
        assertThat(claims.getSubject()).isEqualTo("9");
        assertThat(claims.get("role")).isEqualTo("STUDENT");
        assertThat(result.user().status()).isEqualTo("ACTIVE");
    }

    /** 密码错误时应返回 401 状态码且不签发令牌。 */
    @Test
    void incorrectPasswordDoesNotAuthenticate() {
        when(users.findByUsername("learner")).thenReturn(user("ACTIVE"));
        assertThatThrownBy(() -> service.login(new LoginRequest("learner", "wrong")))
                .extracting("status").isEqualTo(401);
    }

    /** 账号处于禁用状态时登录应返回 403 状态码。 */
    @Test
    void disabledAccountDoesNotAuthenticate() {
        when(users.findByUsername("learner")).thenReturn(user("DISABLED"));
        assertThatThrownBy(() -> service.login(new LoginRequest("learner", "pass")))
                .extracting("status").isEqualTo(403);
    }

    /** 构造测试用户并写入 BCrypt 密码哈希。 */
    private User user(String status) {
        User user = new User();
        user.setId(9L);
        user.setUsername("learner");
        user.setPasswordHash(encoder.encode("pass"));
        user.setRole("STUDENT");
        user.setStatus(status);
        return user;
    }
}
