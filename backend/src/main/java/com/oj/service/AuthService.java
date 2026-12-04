package com.oj.service;

import com.oj.dto.ApiDtos.*;
import com.oj.entity.User;
import com.oj.mapper.UserMapper;
import com.oj.security.JwtService;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;

@Service
public class AuthService {
    private final UserMapper userMapper;
    private final PasswordEncoder passwordEncoder;
    private final JwtService jwtService;

    public AuthService(UserMapper userMapper, PasswordEncoder passwordEncoder, JwtService jwtService) {
        this.userMapper = userMapper;
        this.passwordEncoder = passwordEncoder;
        this.jwtService = jwtService;
    }

    public LoginData login(LoginRequest request) {
        User user = userMapper.findByUsername(request.username().trim());
        if (user == null || !passwordEncoder.matches(request.password(), user.getPasswordHash())) {
            throw new ApiException(401, "用户名或密码错误");
        }
        if (!"ACTIVE".equals(user.getStatus())) {
            throw new ApiException(403, "账号已停用");
        }
        String token = jwtService.issue(user.getId(), user.getRole());
        return new LoginData(token, "Bearer", 480 * 60L, toDto(user));
    }

    public UserDto me(Long userId) {
        return toDto(userMapper.findById(userId));
    }

    private UserDto toDto(User user) {
        return new UserDto(user.getId(), user.getUsername(), user.getDisplayName(), user.getRole(), user.getStatus());
    }

    public static class ApiException extends RuntimeException {
        private final int status;
        public ApiException(int status, String message) {
            super(message);
            this.status = status;
        }
        public int getStatus() { return status; }
    }
}
