package com.oj.dto;

import jakarta.validation.constraints.*;
import java.time.LocalDateTime;

public final class AdminDtos {
    private AdminDtos() {}

    public record AdminUser(Long id, String username, String displayName, String role, String status,
                            LocalDateTime createdAt, long submissionCount, boolean isSuper) {}
    public record CreateUser(@NotBlank @Size(max = 64) String username,
                             @NotBlank @Size(max = 64) String displayName,
                             @NotBlank @Size(min = 6, max = 72) String password,
                             @NotBlank String role) {}
    public record UpdateUser(String role, String status,
                             @Size(max = 64) String displayName,
                             @Size(min = 6, max = 72) String password) {
        public UpdateUser(String role, String status) {
            this(role, status, null, null);
        }
    }
    public record TransferAuthority(@NotNull @Positive Long userId) {}
    public record DeletedUser(Long deletedUserId, long deletedSubmissions) {}
    public record CreateCourse(@NotBlank @Size(max = 64) String code,
                               @NotBlank @Size(max = 200) String title,
                               @Size(max = 2000) String description,
                               @NotNull @Positive Long teacherId) {}
}
