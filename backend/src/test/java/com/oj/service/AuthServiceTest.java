package com.oj.service;

import com.oj.dto.ApiDtos.LoginRequest;
import com.oj.entity.User;
import com.oj.mapper.UserMapper;
import com.oj.security.JwtService;
import org.junit.jupiter.api.Test;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;

import static org.assertj.core.api.Assertions.*;
import static org.mockito.Mockito.*;

class AuthServiceTest {
    private final UserMapper users = mock(UserMapper.class);
    private final BCryptPasswordEncoder encoder = new BCryptPasswordEncoder(4);
    private final JwtService jwt = new JwtService("unit-test-only-signing-key-at-least-thirty-two-bytes", 20);
    private final AuthService service = new AuthService(users, encoder, jwt);

    @Test
    void correctPasswordIssuesSignedToken() {
        when(users.findByUsername("learner")).thenReturn(user("ACTIVE"));
        var result = service.login(new LoginRequest(" learner ", "pass"));
        var claims = jwt.parse(result.token()).getPayload();
        assertThat(claims.getSubject()).isEqualTo("9");
        assertThat(claims.get("role")).isEqualTo("STUDENT");
        assertThat(result.user().status()).isEqualTo("ACTIVE");
    }

    @Test
    void incorrectPasswordDoesNotAuthenticate() {
        when(users.findByUsername("learner")).thenReturn(user("ACTIVE"));
        assertThatThrownBy(() -> service.login(new LoginRequest("learner", "wrong")))
                .extracting("status").isEqualTo(401);
    }

    @Test
    void disabledAccountDoesNotAuthenticate() {
        when(users.findByUsername("learner")).thenReturn(user("DISABLED"));
        assertThatThrownBy(() -> service.login(new LoginRequest("learner", "pass")))
                .extracting("status").isEqualTo(403);
    }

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
