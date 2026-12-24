package com.oj.controller;

import com.oj.dto.ApiDtos.ApiResponse;
import com.oj.dto.ApiDtos.Page;
import com.oj.dto.ApiDtos.ProblemDto;
import com.oj.dto.ApiDtos.StaffSubmissionItem;
import com.oj.dto.TeachingDtos.*;
import com.oj.service.TeachingService;
import com.oj.service.SubmissionService;
import jakarta.validation.Valid;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

import java.util.List;

@RestController
@RequestMapping("/api")
public class TeachingController {
    private final TeachingService teachingService;
    private final SubmissionService submissionService;

    public TeachingController(TeachingService teachingService, SubmissionService submissionService) {
        this.teachingService = teachingService;
        this.submissionService = submissionService;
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

    @PutMapping("/chapters/{id}")
    @PreAuthorize("hasAnyRole('TEACHER','ADMIN')")
    public ApiResponse<ChapterDto> updateChapter(@PathVariable Long id, @Valid @RequestBody ChapterUpdateRequest request) {
        return ApiResponse.ok(teachingService.updateChapter(id, request, userId(), role()));
    }

    @GetMapping("/chapters/{id}/knowledge-points")
    public ApiResponse<List<KnowledgePointDto>> knowledgePoints(@PathVariable Long id) {
        return ApiResponse.ok(teachingService.listKnowledgePoints(id, userId(), role()));
    }

    @GetMapping("/chapters/{id}/problems")
    public ApiResponse<Page<ProblemDto>> chapterProblems(
            @PathVariable Long id,
            @RequestParam(required = false) Long knowledgePointId,
            @RequestParam(required = false) String keyword,
            @RequestParam(required = false) Integer difficulty,
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "20") int pageSize) {
        return ApiResponse.ok(teachingService.listChapterProblems(id, knowledgePointId, userId(), role(), page, pageSize, keyword, difficulty));
    }

    @PostMapping("/knowledge-points")
    @PreAuthorize("hasAnyRole('TEACHER','ADMIN')")
    public ApiResponse<KnowledgePointDto> createKnowledgePoint(@Valid @RequestBody CreateKnowledgePointRequest request) {
        return ApiResponse.ok(teachingService.createKnowledgePoint(request, userId(), role()));
    }

    @PutMapping("/knowledge-points/{id}")
    @PreAuthorize("hasAnyRole('TEACHER','ADMIN')")
    public ApiResponse<KnowledgePointDto> updateKnowledgePoint(@PathVariable Long id,
                                                               @Valid @RequestBody KnowledgePointUpdateRequest request) {
        return ApiResponse.ok(teachingService.updateKnowledgePoint(id, request, userId(), role()));
    }

    @DeleteMapping("/knowledge-points/{id}")
    @PreAuthorize("hasAnyRole('TEACHER','ADMIN')")
    public ApiResponse<Void> deleteKnowledgePoint(@PathVariable Long id) {
        teachingService.deleteKnowledgePoint(id, userId(), role());
        return ApiResponse.ok(null);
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

    @PutMapping("/classes/{id}")
    @PreAuthorize("hasAnyRole('TEACHER','ADMIN')")
    public ApiResponse<ClassDto> updateClass(@PathVariable Long id, @Valid @RequestBody ClassUpdateRequest request) {
        return ApiResponse.ok(teachingService.updateClass(id, request, userId(), role()));
    }

    @GetMapping("/classes/{id}/students")
    @PreAuthorize("hasAnyRole('TEACHER','ADMIN')")
    public ApiResponse<List<StudentDto>> students(@PathVariable Long id) {
        return ApiResponse.ok(teachingService.listStudents(id, userId(), role()));
    }

    @PostMapping("/classes/{id}/students")
    @PreAuthorize("hasAnyRole('TEACHER','ADMIN')")
    public ApiResponse<Void> addStudent(@PathVariable Long id, @Valid @RequestBody AddStudentRequest request) {
        teachingService.addStudent(id, request, userId(), role());
        return ApiResponse.ok(null);
    }

    @PostMapping("/classes/{id}/students/import")
    @PreAuthorize("hasAnyRole('TEACHER','ADMIN')")
    public ApiResponse<TeachingService.ImportResult> importStudents(@PathVariable Long id,
                                                                  @RequestParam("file") MultipartFile file) {
        return ApiResponse.ok(teachingService.importStudents(id, file, userId(), role()));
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

    @PutMapping("/assignments/{id}")
    @PreAuthorize("hasAnyRole('TEACHER','ADMIN')")
    public ApiResponse<AssignmentDto> updateAssignment(@PathVariable Long id,
                                                         @Valid @RequestBody AssignmentUpdateRequest request) {
        return ApiResponse.ok(teachingService.updateAssignment(id, request, userId(), role()));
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

    @PatchMapping("/assignments/{id}/deadline")
    @PreAuthorize("hasAnyRole('TEACHER','ADMIN')")
    public ApiResponse<AssignmentDto> updateDeadline(@PathVariable Long id,
                                                     @Valid @RequestBody AssignmentDeadlineRequest request) {
        return ApiResponse.ok(teachingService.updateAssignmentDeadline(id, request, userId(), role()));
    }

    @GetMapping("/assignments/{id}/statistics")
    @PreAuthorize("hasAnyRole('TEACHER','ADMIN')")
    public ApiResponse<AssignmentStatisticsDto> statistics(@PathVariable Long id) {
        return ApiResponse.ok(teachingService.statistics(id, userId(), role()));
    }

    @GetMapping("/assignments/{id}/students")
    @PreAuthorize("hasAnyRole('TEACHER','ADMIN')")
    public ApiResponse<List<AssignmentStudentProgress>> assignmentStudents(@PathVariable Long id) {
        return ApiResponse.ok(teachingService.assignmentStudentProgress(id, userId(), role()));
    }

    @GetMapping("/assignments/{id}/submissions")
    @PreAuthorize("hasAnyRole('TEACHER','ADMIN')")
    public ApiResponse<Page<StaffSubmissionItem>> assignmentSubmissions(
            @PathVariable Long id,
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "20") int pageSize,
            @RequestParam(required = false) String status,
            @RequestParam(required = false) Long problemId,
            @RequestParam(required = false) Long studentId) {
        return ApiResponse.ok(submissionService.listForStaff(userId(), role(), id, page, pageSize,
                status, problemId, studentId, null));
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
