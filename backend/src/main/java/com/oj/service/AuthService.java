package com.oj.service;

import com.oj.dto.ApiDtos.*;
import com.oj.entity.User;
import com.oj.mapper.UserMapper;
import com.oj.security.JwtService;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.nio.charset.StandardCharsets;

@Service
public class AuthService {
    private static final String DUMMY_HASH = "$2a$10$7EqJtq98hPqEX7fNZaFWoOhi5E3mW6v5E5g6p1l4oG9p5x5n5m5K2";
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
        if (user == null) {
            passwordEncoder.matches(request.password(), DUMMY_HASH);
            throw new ApiException(401, "用户名或密码错误");
        }
        if (!passwordEncoder.matches(request.password(), user.getPasswordHash())) {
            throw new ApiException(401, "用户名或密码错误");
        }
        if (!"ACTIVE".equals(user.getStatus())) {
            throw new ApiException(403, "账号已停用");
        }
        String token = jwtService.issue(user.getId(), user.getRole());
        return new LoginData(token, "Bearer", jwtService.expireSeconds(), toDto(user));
    }

    public UserDto me(Long userId) {
        return toDto(userMapper.findById(userId));
    }

    @Transactional
    public void changePassword(Long userId, ChangePasswordRequest request) {
        User user = userMapper.findById(userId);
        if (user == null) throw new ApiException(404, "账号不存在");
        if (!passwordEncoder.matches(request.currentPassword(), user.getPasswordHash())) {
            throw new ApiException(400, "当前密码不正确");
        }
        if (request.newPassword().getBytes(StandardCharsets.UTF_8).length > 72) {
            throw new ApiException(400, "新密码不得超过 72 字节");
        }
        userMapper.updatePassword(userId, passwordEncoder.encode(request.newPassword()));
    }

    private UserDto toDto(User user) {
        boolean isSuper = "ADMIN".equals(user.getRole()) && userMapper.isSuper(user.getId());
        return new UserDto(user.getId(), user.getUsername(), user.getDisplayName(), user.getRole(), user.getStatus(), isSuper);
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
