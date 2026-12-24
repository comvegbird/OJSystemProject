package com.oj.service;

import com.oj.dto.AdminDtos.*;
import com.oj.dto.ApiDtos.Page;
import com.oj.entity.User;
import com.oj.mapper.UserMapper;
import com.oj.service.AuthService.ApiException;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.nio.charset.StandardCharsets;
import java.time.LocalDateTime;
import java.time.ZoneOffset;
import java.util.Locale;
import java.util.Set;

@Service
public class AdminService {
    private static final Set<String> ROLES = Set.of("STUDENT", "TEACHER", "ADMIN");
    private static final Set<String> STATUSES = Set.of("ACTIVE", "DISABLED");

    private final UserMapper users;
    private final PasswordEncoder passwords;

    public AdminService(UserMapper users, PasswordEncoder passwords) {
        this.users = users;
        this.passwords = passwords;
    }

    public Page<AdminUser> list(int page, int size, String keyword, String role, String status) {
        long offset = ProblemService.pageOffset(page, size);
        if (keyword != null && keyword.length() > 64) throw new ApiException(400, "关键词至多 64 字符");
        String search = keyword == null ? null : keyword.trim();
        String filterRole = enumValue(role, ROLES, "角色无效");
        String filterStatus = enumValue(status, STATUSES, "账号状态无效");
        return new Page<>(users.listForAdmin(filterRole, filterStatus, search, offset, size),
                page, size, users.countForAdmin(filterRole, filterStatus, search));
    }

    @Transactional
    public AdminUser create(CreateUser request, Long actorId) {
        String role = enumValue(request.role(), ROLES, "角色无效");
        if (request.password().getBytes(StandardCharsets.UTF_8).length > 72) {
            throw new ApiException(400, "密码不得超过 72 字节");
        }
        User user = new User();
        user.setUsername(request.username().trim());
        user.setDisplayName(request.displayName().trim());
        user.setPasswordHash(passwords.encode(request.password()));
        user.setRole(role);
        user.setStatus("ACTIVE");
        user.setCreatedAt(LocalDateTime.now(ZoneOffset.UTC));
        lockAndCheckActor(actorId);
        try {
            users.insert(user);
        } catch (DuplicateKeyException e) {
            throw new ApiException(409, "用户名已存在");
        }
        return toDto(user, null);
    }

    @Transactional
    public AdminUser update(Long id, UpdateUser request, Long actorId) {
        Long authority = lockAndCheckActor(actorId);
        User user = requireTarget(id);
        requireMutable(id, actorId, authority);
        String role = enumValue(request.role(), ROLES, "角色无效");
        String status = enumValue(request.status(), STATUSES, "账号状态无效");
        String displayName = request.displayName() == null || request.displayName().isBlank() ? null : request.displayName().trim();
        String newPassword = request.password() == null || request.password().isEmpty() ? null : request.password();
        if (role == null && status == null && displayName == null && newPassword == null) {
            throw new ApiException(400, "至少提供一个修改字段");
        }
        if (id.equals(actorId) && ("DISABLED".equals(status) || (role != null && !"ADMIN".equals(role)))) {
            throw new ApiException(400, "不能停用或降级自己的账号");
        }
        if (role != null && !role.equals(user.getRole())) {
            if ((!"STUDENT".equals(role) && users.hasMembership(id))
                    || ("STUDENT".equals(role) && users.ownsTeachingResources(id))) {
                throw new ApiException(409, "账号仍有关联班级或教学资源");
            }
            user.setRole(role);
        }
        if (status != null) user.setStatus(status);
        if (displayName != null) user.setDisplayName(displayName);
        users.updateAccess(user);
        if (newPassword != null) {
            if (newPassword.getBytes(StandardCharsets.UTF_8).length > 72) {
                throw new ApiException(400, "密码不得超过 72 字节");
            }
            users.updatePassword(id, passwords.encode(newPassword));
        }
        return toDto(user, authority);
    }

    @Transactional
    public DeletedUser delete(Long id, Long actorId) {
        Long authority = lockAndCheckActor(actorId);
        requireTarget(id);
        requireMutable(id, actorId, authority);
        if (id.equals(actorId)) throw new ApiException(400, "不能删除自己的账号");
        try {
            users.delete(id);
        } catch (DataIntegrityViolationException e) {
            throw new ApiException(409, "账号仍有关联数据，请停用账号以保留记录");
        }
        return new DeletedUser(id, 0);
    }

    @Transactional
    public AdminUser transfer(Long targetId, Long actorId) {
        Long authority = lockAndCheckActor(actorId);
        if (!actorId.equals(authority)) throw new ApiException(403, "只有系统管理员可以转让权限");
        if (actorId.equals(targetId)) throw new ApiException(400, "不能转给自己");
        User target = requireTarget(targetId);
        if (!"ADMIN".equals(target.getRole()) || !"ACTIVE".equals(target.getStatus())) {
            throw new ApiException(400, "只能转给已启用的管理员");
        }
        users.transferAuthority(targetId);
        return toDto(target, targetId);
    }

    private Long lockAndCheckActor(Long actorId) {
        Long authority = users.lockAuthority();
        User actor = users.lockUser(actorId);
        if (actor == null || !"ACTIVE".equals(actor.getStatus()) || !"ADMIN".equals(actor.getRole())) {
            throw new ApiException(403, "管理员权限已变更");
        }
        return authority;
    }

    private User requireTarget(Long id) {
        User user = users.lockUser(id);
        if (user == null) throw new ApiException(404, "用户不存在");
        return user;
    }

    private void requireMutable(Long id, Long actorId, Long authority) {
        if (id.equals(authority) && !id.equals(actorId)) throw new ApiException(403, "系统管理员账号受保护");
    }

    private AdminUser toDto(User user, Long authority) {
        return new AdminUser(user.getId(), user.getUsername(), user.getDisplayName(), user.getRole(), user.getStatus(),
                user.getCreatedAt(), users.countSubmissions(user.getId()), user.getId().equals(authority));
    }

    private String enumValue(String value, Set<String> allowed, String message) {
        if (value == null) return null;
        String normalized = value.trim().toUpperCase(Locale.ROOT);
        if (!allowed.contains(normalized)) throw new ApiException(400, message);
        return normalized;
    }
}
