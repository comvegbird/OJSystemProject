package com.oj.service;

import com.oj.dto.ApiDtos.ProblemDto;
import com.oj.dto.ApiDtos.Page;
import com.oj.dto.TeachingDtos.*;
import com.oj.entity.*;
import com.oj.mapper.ProblemMapper;
import com.oj.mapper.TeachingMapper;
import com.oj.mapper.UserMapper;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.time.ZoneOffset;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

@Service
public class TeachingService {
    private final TeachingMapper teachingMapper;
    private final ProblemMapper problemMapper;
    private final UserMapper userMapper;
    private final ProblemService problemService;

    public TeachingService(TeachingMapper teachingMapper, ProblemMapper problemMapper,
                           UserMapper userMapper, ProblemService problemService) {
        this.teachingMapper = teachingMapper;
        this.problemMapper = problemMapper;
        this.userMapper = userMapper;
        this.problemService = problemService;
    }

    public List<CourseDto> listCourses(Long userId, String role) {
        return teachingMapper.listCourses(role, userId).stream().map(this::toCourseDto).toList();
    }

    public List<ChapterDto> listChapters(Long courseId, Long userId, String role) {
        requireCourseAccess(courseId, userId, role);
        return teachingMapper.listChapters(courseId).stream().map(this::toChapterDto).toList();
    }

    @Transactional
    public ChapterDto createChapter(CreateChapterRequest request, Long userId, String role) {
        requireCourseManage(request.courseId(), userId, role);
        Chapter chapter = new Chapter();
        chapter.setCourseId(request.courseId());
        chapter.setTitle(request.title().trim());
        chapter.setSortOrder(request.sortOrder() == null ? 0 : request.sortOrder());
        chapter.setCreatedAt(LocalDateTime.now());
        teachingMapper.insertChapter(chapter);
        return toChapterDto(chapter);
    }

    public List<KnowledgePointDto> listKnowledgePoints(Long chapterId, Long userId, String role) {
        requireChapterAccess(chapterId, userId, role);
        return teachingMapper.listKnowledgePoints(chapterId).stream().map(this::toKnowledgeDto).toList();
    }

    public Page<ProblemDto> listChapterProblems(Long chapterId, Long knowledgePointId, Long userId, String role, int page, int pageSize) {
        requireChapterAccess(chapterId, userId, role);
        return problemService.list(userId, role, null, null, null, chapterId, knowledgePointId, page, pageSize);
    }

    @Transactional
    public KnowledgePointDto createKnowledgePoint(CreateKnowledgePointRequest request, Long userId, String role) {
        requireChapterManage(request.chapterId(), userId, role);
        KnowledgePoint point = new KnowledgePoint();
        point.setChapterId(request.chapterId());
        point.setTitle(request.title().trim());
        point.setDescription(request.description());
        point.setCreatedAt(LocalDateTime.now());
        teachingMapper.insertKnowledgePoint(point);
        return toKnowledgeDto(point);
    }

    public List<ClassDto> listClasses(Long userId, String role) {
        return teachingMapper.listClasses(role, userId).stream().map(this::toClassDto).toList();
    }

    @Transactional
    public void setProblemKnowledgePoints(Long problemId, List<Long> ids, Long userId, String role) {
        Problem problem = problemMapper.findById(problemId);
        if (problem == null) throw new AuthService.ApiException(404, "题目不存在");
        if (!"ADMIN".equals(role) && !userId.equals(problem.getCreatedBy())) {
            throw new AuthService.ApiException(403, "无权管理该题目");
        }
        for (Long id : ids) {
            KnowledgePoint point = teachingMapper.findKnowledgePoint(id);
            if (point == null) throw new AuthService.ApiException(400, "知识点不存在");
            requireChapterManage(point.getChapterId(), userId, role);
        }
        teachingMapper.removeProblemKnowledgePoints(problemId);
        ids.stream().distinct().forEach(pointId -> teachingMapper.addProblemKnowledgePoint(problemId, pointId));
    }

    @Transactional
    public ClassDto createClass(CreateClassRequest request, Long userId, String role) {
        requireCourseManage(request.courseId(), userId, role);
        ClassGroup group = new ClassGroup();
        group.setCourseId(request.courseId());
        group.setName(request.name().trim());
        group.setTeacherId(userId);
        group.setCreatedAt(LocalDateTime.now());
        teachingMapper.insertClass(group);
        return toClassDto(group);
    }

    public List<StudentDto> listStudents(Long classId, Long userId, String role) {
        requireClassAccess(classId, userId, role);
        return teachingMapper.listStudents(classId).stream()
                .map(u -> new StudentDto(u.getId(), u.getUsername(), u.getDisplayName())).toList();
    }

    @Transactional
    public void addStudent(Long classId, AddStudentRequest request, Long userId, String role) {
        requireClassManage(classId, userId, role);
        User student = userMapper.findById(request.studentId());
        if (student == null || !"STUDENT".equals(student.getRole())) {
            throw new AuthService.ApiException(400, "账号不存在或不是学生");
        }
        try {
            teachingMapper.addStudent(classId, student.getId());
        } catch (DuplicateKeyException e) {
            throw new AuthService.ApiException(409, "学生已在班级中");
        }
    }

    @Transactional
    public void removeStudent(Long classId, Long studentId, Long userId, String role) {
        requireClassManage(classId, userId, role);
        teachingMapper.removeStudent(classId, studentId);
    }

    public List<AssignmentDto> listAssignments(Long userId, String role) {
        return teachingMapper.listAssignments(role, userId).stream().map(a -> toAssignmentDto(a, userId, role)).toList();
    }

    @Transactional
    public AssignmentDto createAssignment(CreateAssignmentRequest request, Long userId, String role) {
        requireClassManage(request.classId(), userId, role);
        if (request.chapterId() != null) {
            Chapter chapter = teachingMapper.findChapter(request.chapterId());
            if (chapter == null || !chapter.getCourseId().equals(teachingMapper.findClass(request.classId()).getCourseId())) {
                throw new AuthService.ApiException(400, "章节不属于作业班级的课程");
            }
        }
        if (request.problemIds().stream().distinct().count() != request.problemIds().size()) {
            throw new AuthService.ApiException(400, "作业题目不能重复");
        }
        for (Long problemId : request.problemIds()) {
            if (problemMapper.findById(problemId) == null) throw new AuthService.ApiException(400, "题目不存在");
        }
        LocalDateTime now = LocalDateTime.now();
        Assignment assignment = new Assignment();
        assignment.setClassId(request.classId());
        assignment.setChapterId(request.chapterId());
        assignment.setTitle(request.title().trim());
        assignment.setDescription(request.description());
        assignment.setStatus("DRAFT");
        assignment.setDeadline(request.deadline());
        assignment.setCreatedBy(userId);
        assignment.setCreatedAt(now);
        assignment.setUpdatedAt(now);
        teachingMapper.insertAssignment(assignment);
        int order = 1;
        for (Long problemId : request.problemIds()) {
            teachingMapper.addAssignmentProblem(assignment.getId(), problemId, order++);
        }
        return toAssignmentDto(assignment, userId, role);
    }

    @Transactional
    public AssignmentDto publishAssignment(Long id, Long userId, String role) {
        Assignment assignment = teachingMapper.findAssignment(id);
        if (assignment == null) throw new AuthService.ApiException(404, "作业不存在");
        requireClassManage(assignment.getClassId(), userId, role);
        if (teachingMapper.countAssignmentProblems(id) == 0) throw new AuthService.ApiException(400, "作业不能为空");
        assignment.setStatus("PUBLISHED");
        assignment.setUpdatedAt(LocalDateTime.now());
        teachingMapper.updateAssignment(assignment);
        return toAssignmentDto(assignment, userId, role);
    }

    public AssignmentDto assignmentDetail(Long id, Long userId, String role) {
        return toAssignmentDto(requireAssignmentAccess(id, userId, role), userId, role);
    }

    void requireTeacherSubmissionAccess(Long assignmentId, Long teacherId) {
        Assignment assignment = assignmentId == null ? null : teachingMapper.findAssignment(assignmentId);
        if (assignment == null) throw new AuthService.ApiException(403, "无权访问该提交");
        requireClassAccess(assignment.getClassId(), teacherId, "TEACHER");
    }

    public ProblemDto assignmentProblem(Long assignmentId, Long problemId, Long userId, String role) {
        requireAssignmentAccess(assignmentId, userId, role);
        Problem problem = teachingMapper.listAssignmentProblems(assignmentId).stream()
                .filter(p -> p.getId().equals(problemId) && visibleInAssignment(p, role))
                .findFirst().orElseThrow(() -> new AuthService.ApiException(404, "作业题目不存在"));
        return problemService.detail(problem, userId, role);
    }

    public AssignmentStatisticsDto statistics(Long id, Long userId, String role) {
        Assignment assignment = teachingMapper.findAssignment(id);
        if (assignment == null) throw new AuthService.ApiException(404, "作业不存在");
        requireClassAccess(assignment.getClassId(), userId, role);
        long students = teachingMapper.countStudents(assignment.getClassId());
        long submissions = teachingMapper.countSubmissions(id);
        long accepted = teachingMapper.countAcceptedStudents(id);
        double rate = students == 0 ? 0 : accepted * 100.0 / students;
        return new AssignmentStatisticsDto(id, students, submissions, accepted, rate);
    }

    public Assignment requirePublishedAssignment(Long id, Long userId) {
        Assignment assignment = teachingMapper.findAssignment(id);
        if (assignment == null || "DRAFT".equals(assignment.getStatus())) {
            throw new AuthService.ApiException(404, "作业不存在或未发布");
        }
        if (teachingMapper.isClassStudent(assignment.getClassId(), userId) == 0) {
            throw new AuthService.ApiException(403, "不属于该作业班级");
        }
        if ("CLOSED".equals(assignment.getStatus()) || assignment.getDeadline() != null
                && !assignment.getDeadline().isAfter(LocalDateTime.now(ZoneOffset.UTC))) {
            throw new AuthService.ApiException(409, "作业已截止");
        }
        return assignment;
    }

    public void requireProblemInAssignment(Long assignmentId, Long problemId) {
        boolean exists = teachingMapper.listAssignmentProblems(assignmentId).stream()
                .anyMatch(p -> p.getId().equals(problemId));
        if (!exists) throw new AuthService.ApiException(400, "题目不属于该作业");
    }

    private AssignmentDto toAssignmentDto(Assignment assignment, Long userId, String role) {
        List<ProblemDto> problems = teachingMapper.listAssignmentProblems(assignment.getId()).stream()
                .filter(p -> visibleInAssignment(p, role))
                .map(p -> problemService.detail(p, userId, role)).toList();
        Map<Long, String> progress = "STUDENT".equals(role) ? teachingMapper.assignmentProgress(assignment.getId(), userId)
                .stream().collect(Collectors.toMap(AssignmentProblemProgress::problemId, AssignmentProblemProgress::status)) : null;
        return new AssignmentDto(assignment.getId(), assignment.getClassId(), assignment.getChapterId(),
                assignment.getTitle(), assignment.getDescription(), assignment.getStatus(),
                assignment.getDeadline(), assignment.getCreatedBy(), assignment.getCreatedAt(), problems, progress);
    }

    private boolean visibleInAssignment(Problem problem, String role) {
        return !"STUDENT".equals(role) || "public".equals(problem.getVisibility()) || "class".equals(problem.getVisibility());
    }

    private Assignment requireAssignmentAccess(Long id, Long userId, String role) {
        Assignment assignment = teachingMapper.findAssignment(id);
        if (assignment == null || "STUDENT".equals(role) && "DRAFT".equals(assignment.getStatus())) {
            throw new AuthService.ApiException(404, "作业不存在");
        }
        requireClassAccess(assignment.getClassId(), userId, role);
        return assignment;
    }

    private void requireCourseAccess(Long courseId, Long userId, String role) {
        Course course = teachingMapper.findCourse(courseId);
        if (course == null) throw new AuthService.ApiException(404, "课程不存在");
        if ("ADMIN".equals(role)) return;
        if ("TEACHER".equals(role) && course.getTeacherId().equals(userId)) return;
        if ("STUDENT".equals(role)) {
            boolean ok = teachingMapper.listClasses(role, userId).stream().anyMatch(c -> c.getCourseId().equals(courseId));
            if (ok) return;
        }
        throw new AuthService.ApiException(403, "无权访问该课程");
    }

    private void requireCourseManage(Long courseId, Long userId, String role) {
        Course course = teachingMapper.findCourse(courseId);
        if (course == null) throw new AuthService.ApiException(404, "课程不存在");
        if (!"ADMIN".equals(role) && !course.getTeacherId().equals(userId)) {
            throw new AuthService.ApiException(403, "无权管理该课程");
        }
    }

    private void requireChapterAccess(Long chapterId, Long userId, String role) {
        Chapter chapter = teachingMapper.findChapter(chapterId);
        if (chapter == null) throw new AuthService.ApiException(404, "章节不存在");
        requireCourseAccess(chapter.getCourseId(), userId, role);
    }

    private void requireChapterManage(Long chapterId, Long userId, String role) {
        Chapter chapter = teachingMapper.findChapter(chapterId);
        if (chapter == null) throw new AuthService.ApiException(404, "章节不存在");
        requireCourseManage(chapter.getCourseId(), userId, role);
    }

    private void requireClassAccess(Long classId, Long userId, String role) {
        ClassGroup group = teachingMapper.findClass(classId);
        if (group == null) throw new AuthService.ApiException(404, "班级不存在");
        if ("ADMIN".equals(role)) return;
        if ("TEACHER".equals(role) && group.getTeacherId().equals(userId)) return;
        if ("STUDENT".equals(role) && teachingMapper.isClassStudent(classId, userId) > 0) return;
        throw new AuthService.ApiException(403, "无权访问该班级");
    }

    private void requireClassManage(Long classId, Long userId, String role) {
        ClassGroup group = teachingMapper.findClass(classId);
        if (group == null) throw new AuthService.ApiException(404, "班级不存在");
        if (!"ADMIN".equals(role) && !group.getTeacherId().equals(userId)) {
            throw new AuthService.ApiException(403, "无权管理该班级");
        }
    }

    private CourseDto toCourseDto(Course c) {
        return new CourseDto(c.getId(), c.getCode(), c.getTitle(), c.getDescription(), c.getTeacherId(), c.getCreatedAt());
    }

    private ChapterDto toChapterDto(Chapter c) {
        return new ChapterDto(c.getId(), c.getCourseId(), c.getTitle(), c.getSortOrder(), c.getCreatedAt());
    }

    private KnowledgePointDto toKnowledgeDto(KnowledgePoint k) {
        return new KnowledgePointDto(k.getId(), k.getChapterId(), k.getTitle(), k.getDescription(), k.getCreatedAt());
    }

    private ClassDto toClassDto(ClassGroup c) {
        return new ClassDto(c.getId(), c.getCourseId(), c.getName(), c.getTeacherId(), c.getCreatedAt());
    }
}
