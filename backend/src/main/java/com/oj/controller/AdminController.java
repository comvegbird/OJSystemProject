package com.oj.controller;

import com.oj.dto.AdminDtos.*;
import com.oj.dto.ApiDtos.*;
import com.oj.dto.TeachingDtos.CourseDto;
import com.oj.service.AdminService;
import com.oj.service.SubmissionService;
import com.oj.service.TeachingService;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/admin")
@PreAuthorize("hasRole('ADMIN')")
public class AdminController {
    private final AdminService admin;
    private final SubmissionService submissions;
    private final TeachingService teaching;

    public AdminController(AdminService admin, SubmissionService submissions, TeachingService teaching) {
        this.admin = admin;
        this.submissions = submissions;
        this.teaching = teaching;
    }

    @GetMapping("/users")
    public ApiResponse<Page<AdminUser>> users(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "20") int pageSize,
            @RequestParam(required = false) String keyword,
            @RequestParam(required = false) String role,
            @RequestParam(required = false) String status) {
        return ApiResponse.ok(admin.list(page, pageSize, keyword, role, status));
    }

    @PostMapping("/users")
    @ResponseStatus(HttpStatus.CREATED)
    public ApiResponse<AdminUser> createUser(@Valid @RequestBody CreateUser request) {
        return ApiResponse.ok(admin.create(request, userId()));
    }

    @PatchMapping("/users/{id}")
    public ApiResponse<AdminUser> updateUser(@PathVariable Long id, @Valid @RequestBody UpdateUser request) {
        return ApiResponse.ok(admin.update(id, request, userId()));
    }

    @DeleteMapping("/users/{id}")
    public ApiResponse<DeletedUser> deleteUser(@PathVariable Long id) {
        return ApiResponse.ok(admin.delete(id, userId()));
    }

    @PostMapping("/transfer-super")
    public ApiResponse<AdminUser> transfer(@Valid @RequestBody TransferAuthority request) {
        return ApiResponse.ok(admin.transfer(request.userId(), userId()));
    }

    @PostMapping("/courses")
    @ResponseStatus(HttpStatus.CREATED)
    public ApiResponse<CourseDto> createCourse(@Valid @RequestBody CreateCourse request) {
        return ApiResponse.ok(teaching.createCourse(request));
    }

    @GetMapping("/submissions")
    public ApiResponse<Page<StaffSubmissionItem>> listSubmissions(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "20") int pageSize,
            @RequestParam(required = false) String status,
            @RequestParam(required = false) Long problemId,
            @RequestParam(required = false) Long assignmentId,
            @RequestParam(required = false) Long userId,
            @RequestParam(required = false) String keyword) {
        return ApiResponse.ok(submissions.listForStaff(userId(), "ADMIN", assignmentId, page, pageSize,
                status, problemId, userId, keyword));
    }

    @GetMapping("/submissions/{id}")
    public ApiResponse<SubmissionDto> submission(@PathVariable Long id) {
        return ApiResponse.ok(submissions.detail(id, userId(), "ADMIN"));
    }

    private Long userId() {
        return Long.valueOf(SecurityContextHolder.getContext().getAuthentication().getName());
    }
}
