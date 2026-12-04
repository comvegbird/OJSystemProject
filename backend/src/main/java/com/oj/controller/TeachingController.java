package com.oj.controller;

import com.oj.dto.ApiDtos.ApiResponse;
import com.oj.dto.ApiDtos.Page;
import com.oj.dto.ApiDtos.ProblemDto;
import com.oj.dto.TeachingDtos.*;
import com.oj.service.TeachingService;
import jakarta.validation.Valid;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api")
public class TeachingController {
    private final TeachingService teachingService;

    public TeachingController(TeachingService teachingService) {
        this.teachingService = teachingService;
    }

    @GetMapping("/courses")
    public ApiResponse<List<CourseDto>> courses() {
        return ApiResponse.ok(teachingService.listCourses(userId(), role()));
    }

    @GetMapping("/courses/{id}/chapters")
    public ApiResponse<List<ChapterDto>> chapters(@PathVariable Long id) {
        return ApiResponse.ok(teachingService.listChapters(id, userId(), role()));
    }

    @PostMapping("/chapters")
    @PreAuthorize("hasAnyRole('TEACHER','ADMIN')")
    public ApiResponse<ChapterDto> createChapter(@Valid @RequestBody CreateChapterRequest request) {
        return ApiResponse.ok(teachingService.createChapter(request, userId(), role()));
    }

    @GetMapping("/chapters/{id}/knowledge-points")
    public ApiResponse<List<KnowledgePointDto>> knowledgePoints(@PathVariable Long id) {
        return ApiResponse.ok(teachingService.listKnowledgePoints(id, userId(), role()));
    }

    @GetMapping("/chapters/{id}/problems")
    public ApiResponse<Page<ProblemDto>> chapterProblems(
            @PathVariable Long id,
            @RequestParam(required = false) Long knowledgePointId,
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "20") int pageSize) {
        return ApiResponse.ok(teachingService.listChapterProblems(id, knowledgePointId, userId(), role(), page, pageSize));
    }

    @PostMapping("/knowledge-points")
    @PreAuthorize("hasAnyRole('TEACHER','ADMIN')")
    public ApiResponse<KnowledgePointDto> createKnowledgePoint(@Valid @RequestBody CreateKnowledgePointRequest request) {
        return ApiResponse.ok(teachingService.createKnowledgePoint(request, userId(), role()));
    }

    @GetMapping("/classes")
    public ApiResponse<List<ClassDto>> classes() {
        return ApiResponse.ok(teachingService.listClasses(userId(), role()));
    }

    @PostMapping("/classes")
    @PreAuthorize("hasAnyRole('TEACHER','ADMIN')")
    public ApiResponse<ClassDto> createClass(@Valid @RequestBody CreateClassRequest request) {
        return ApiResponse.ok(teachingService.createClass(request, userId(), role()));
    }

    @GetMapping("/classes/{id}/students")
    public ApiResponse<List<StudentDto>> students(@PathVariable Long id) {
        return ApiResponse.ok(teachingService.listStudents(id, userId(), role()));
    }

    @PostMapping("/classes/{id}/students")
    @PreAuthorize("hasAnyRole('TEACHER','ADMIN')")
    public ApiResponse<Void> addStudent(@PathVariable Long id, @Valid @RequestBody AddStudentRequest request) {
        teachingService.addStudent(id, request, userId(), role());
        return ApiResponse.ok(null);
    }

    @DeleteMapping("/classes/{id}/students/{studentId}")
    @PreAuthorize("hasAnyRole('TEACHER','ADMIN')")
    public ApiResponse<Void> removeStudent(@PathVariable Long id, @PathVariable Long studentId) {
        teachingService.removeStudent(id, studentId, userId(), role());
        return ApiResponse.ok(null);
    }

    @GetMapping("/assignments")
    public ApiResponse<List<AssignmentDto>> assignments() {
        return ApiResponse.ok(teachingService.listAssignments(userId(), role()));
    }

    @PostMapping("/assignments")
    @PreAuthorize("hasAnyRole('TEACHER','ADMIN')")
    public ApiResponse<AssignmentDto> createAssignment(@Valid @RequestBody CreateAssignmentRequest request) {
        return ApiResponse.ok(teachingService.createAssignment(request, userId(), role()));
    }

    @GetMapping("/assignments/{id}")
    public ApiResponse<AssignmentDto> assignment(@PathVariable Long id) {
        return ApiResponse.ok(teachingService.assignmentDetail(id, userId(), role()));
    }

    @PostMapping("/assignments/{id}/publish")
    @PreAuthorize("hasAnyRole('TEACHER','ADMIN')")
    public ApiResponse<AssignmentDto> publish(@PathVariable Long id) {
        return ApiResponse.ok(teachingService.publishAssignment(id, userId(), role()));
    }

    @GetMapping("/assignments/{id}/statistics")
    @PreAuthorize("hasAnyRole('TEACHER','ADMIN')")
    public ApiResponse<AssignmentStatisticsDto> statistics(@PathVariable Long id) {
        return ApiResponse.ok(teachingService.statistics(id, userId(), role()));
    }

    private Long userId() {
        return Long.valueOf(SecurityContextHolder.getContext().getAuthentication().getName());
    }

    private String role() {
        var auth = SecurityContextHolder.getContext().getAuthentication();
        return auth.getAuthorities().stream().anyMatch(a -> a.getAuthority().equals("ROLE_ADMIN")) ? "ADMIN" :
                auth.getAuthorities().stream().anyMatch(a -> a.getAuthority().equals("ROLE_TEACHER")) ? "TEACHER" : "STUDENT";
    }
}
