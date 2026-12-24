package com.oj.service;

import com.oj.dto.AdminDtos.CreateCourse;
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
import org.springframework.web.multipart.MultipartFile;
import java.util.ArrayList;

import java.time.LocalDateTime;
import java.time.ZoneOffset;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.HashSet;
import java.util.Map;
import java.util.Objects;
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

    @Transactional
    public CourseDto createCourse(CreateCourse request) {
        User teacher = userMapper.lockUser(request.teacherId());
        if (teacher == null || !"ACTIVE".equals(teacher.getStatus()) || !"TEACHER".equals(teacher.getRole())) {
            throw new AuthService.ApiException(400, "课程须关联已启用的教师");
        }
        Course course = new Course();
        course.setCode(request.code().trim());
        course.setTitle(request.title().trim());
        course.setDescription(request.description());
        course.setTeacherId(teacher.getId());
        course.setCreatedAt(LocalDateTime.now(ZoneOffset.UTC));
        try {
            teachingMapper.insertCourse(course);
        } catch (DuplicateKeyException e) {
            throw new AuthService.ApiException(409, "课程代码已存在");
        }
        return toCourseDto(course);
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

    public ChapterDto updateChapter(Long id, ChapterUpdateRequest request, Long userId, String role) {
        Chapter chapter = requireChapterManage(id, userId, role);
        chapter.setTitle(request.title().trim());
        if (request.sortOrder() != null) chapter.setSortOrder(request.sortOrder());
        teachingMapper.updateChapter(chapter);
        return toChapterDto(chapter);
    }

    public List<KnowledgePointDto> listKnowledgePoints(Long chapterId, Long userId, String role) {
        requireChapterAccess(chapterId, userId, role);
        return teachingMapper.listKnowledgePoints(chapterId).stream().map(this::toKnowledgeDto).toList();
    }

    public Page<ProblemDto> listChapterProblems(Long chapterId, Long knowledgePointId, Long userId, String role,
                                                 int page, int pageSize, String keyword, Integer difficulty) {
        requireChapterAccess(chapterId, userId, role);
        return problemService.list(userId, role, keyword, difficulty, null, chapterId, knowledgePointId, page, pageSize);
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

    public KnowledgePointDto updateKnowledgePoint(Long id, KnowledgePointUpdateRequest request, Long userId, String role) {
        KnowledgePoint point = teachingMapper.findKnowledgePoint(id);
        if (point == null) throw new AuthService.ApiException(404, "知识点不存在");
        requireChapterManage(point.getChapterId(), userId, role);
        point.setTitle(request.title().trim());
        point.setDescription(request.description());
        teachingMapper.updateKnowledgePoint(point);
        return toKnowledgeDto(point);
    }

    @Transactional
    public void deleteKnowledgePoint(Long id, Long userId, String role) {
        KnowledgePoint point = teachingMapper.findKnowledgePoint(id);
        if (point == null) throw new AuthService.ApiException(404, "知识点不存在");
        requireChapterManage(point.getChapterId(), userId, role);
        teachingMapper.deleteKnowledgePoint(id);
    }

    public List<ClassDto> listClasses(Long userId, String role) {
        return teachingMapper.listClasses(role, userId).stream().map(this::toClassDto).toList();
    }

    @Transactional
    public void setProblemKnowledgePoints(Long problemId, List<Long> ids, Long userId, String role) {
        problemService.requireManagedProblem(problemMapper.lockProblem(problemId), userId, role);
        var previous = new HashSet<>(teachingMapper.listProblemKnowledgePointIds(problemId));
        // 只检查新增和移除的知识点。解除绑定也需要对应章节的管理权限。
        var next = new HashSet<>(ids);
        var changed = new HashSet<>(previous);
        changed.addAll(next);
        changed.removeIf(id -> previous.contains(id) && next.contains(id));
        for (Long id : changed) {
            KnowledgePoint point = teachingMapper.findKnowledgePoint(id);
            if (point == null) throw new AuthService.ApiException(400, "知识点不存在");
            requireChapterManage(point.getChapterId(), userId, role);
        }
        teachingMapper.removeProblemKnowledgePoints(problemId);
        ids.stream().distinct().forEach(pointId -> teachingMapper.addProblemKnowledgePoint(problemId, pointId));
    }

    public List<Long> listProblemKnowledgePoints(Long problemId, Long userId, String role) {
        problemService.requireManagedProblem(problemMapper.findById(problemId), userId, role);
        return teachingMapper.listProblemKnowledgePointIds(problemId);
    }

    @Transactional
    public ClassDto createClass(CreateClassRequest request, Long userId, String role) {
        Course course = requireCourseManage(request.courseId(), userId, role);
        ClassGroup group = new ClassGroup();
        group.setCourseId(request.courseId());
        group.setName(request.name().trim());
        applySettings(group, request.description(), request.semester(), request.announcement());
        group.setTeacherId(course.getTeacherId());
        group.setCreatedAt(LocalDateTime.now());
        try {
            teachingMapper.insertClass(group);
        } catch (DuplicateKeyException e) {
            throw new AuthService.ApiException(409, "课程内已存在同名班级");
        }
        return toClassDto(group);
    }

    // 兼容只提交名称的旧客户端。省略字段保留原值，提交空字符串则清空。
    private void applySettings(ClassGroup group, String description, String semester, String announcement) {
        if (description != null) group.setDescription(description.strip());
        if (semester != null) group.setSemester(semester.strip());
        if (announcement != null) group.setAnnouncement(announcement.strip());
    }

    @Transactional
    public ClassDto updateClass(Long id, ClassUpdateRequest request, Long userId, String role) {
        ClassGroup group = checkManager(teachingMapper.lockClass(id), userId, role);
        applySettings(group, request.description(), request.semester(), request.announcement());
        if (request.archived() != null) group.setArchived(request.archived());
        group.setName(request.name().trim());
        try {
            teachingMapper.updateClass(group);
        } catch (DuplicateKeyException e) {
            throw new AuthService.ApiException(409, "课程内已存在同名班级");
        }
        return toClassDto(group);
    }

    public List<StudentDto> listStudents(Long classId, Long userId, String role) {
        requireClassManage(classId, userId, role);
        return teachingMapper.listStudents(classId).stream()
                .map(u -> new StudentDto(u.getId(), u.getUsername(), u.getDisplayName())).toList();
    }

    public record ImportResult(int added, int skipped, int failed, List<String> details) {}

    @Transactional
    public ImportResult importStudents(Long classId, MultipartFile file, Long userId, String role) {
        requireActiveClass(classId, userId, role);
        var rows = StudentRoster.read(file);
        var details = new ArrayList<String>();
        var seen = new HashSet<String>();
        int added = 0, skipped = 0, failed = 0;
        for (var row : rows) {
            String prefix = "第 " + row.number() + " 行 · ";
            String name = row.username();
            if (name.isEmpty() || name.length() > 64) {
                failed++;
                details.add(prefix + "请填写 1–64 个字符的用户名，不支持公式");
            } else if (!seen.add(name)) {
                skipped++;
                details.add(prefix + "表内重复");
            } else {
                try {
                    addStudent(classId, new AddStudentRequest(null, name), userId, role);
                    added++;
                } catch (AuthService.ApiException e) {
                    if (e.getStatus() == 409) skipped++;
                    else if (e.getStatus() == 400) failed++;
                    else throw e;
                    details.add(prefix + e.getMessage());
                }
            }
        }
        return new ImportResult(added, skipped, failed, details);
    }

    @Transactional
    public void addStudent(Long classId, AddStudentRequest request, Long userId, String role) {
        requireActiveClass(classId, userId, role);
        String username = request.username() == null ? "" : request.username().trim();
        if ((request.studentId() == null) == username.isEmpty()) {
            throw new AuthService.ApiException(400, "请提供学生编号或用户名之一");
        }
        User student = request.studentId() != null ? userMapper.lockUser(request.studentId())
                : userMapper.lockUserByUsername(username);
        if (student == null || !"STUDENT".equals(student.getRole()) || !"ACTIVE".equals(student.getStatus())) {
            throw new AuthService.ApiException(400, "账号不存在或不是已启用的学生");
        }
        try {
            teachingMapper.addStudent(classId, student.getId());
        } catch (DuplicateKeyException e) {
            throw new AuthService.ApiException(409, "学生已在班级中");
        }
    }

    @Transactional
    public void removeStudent(Long classId, Long studentId, Long userId, String role) {
        requireActiveClass(classId, userId, role);
        teachingMapper.removeStudent(classId, studentId);
    }

    public List<AssignmentDto> listAssignments(Long userId, String role) {
        return teachingMapper.listAssignments(role, userId).stream().map(a -> toAssignmentDto(a, userId, role)).toList();
    }

    @Transactional
    public AssignmentDto createAssignment(CreateAssignmentRequest request, Long userId, String role) {
        ClassGroup group = requireActiveClass(request.classId(), userId, role);
        validateAssignmentContent(group, request.chapterId(), request.problemIds(), userId, role);
        LocalDateTime now = LocalDateTime.now(ZoneOffset.UTC);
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
        addAssignmentProblems(assignment.getId(), request.problemIds(), request.problemScores());
        return toAssignmentDto(assignment, userId, role);
    }

    @Transactional
    public AssignmentDto updateAssignment(Long id, AssignmentUpdateRequest request, Long userId, String role) {
        Assignment assignment = lockAssignment(id);
        ClassGroup group = requireActiveClass(assignment.getClassId(), userId, role);
        if ("CLOSED".equals(assignment.getStatus())) {
            throw new AuthService.ApiException(409, "作业已关闭，无法编辑");
        }
        validateAssignmentContent(group, request.chapterId(), request.problemIds(), userId, role);
        LocalDateTime now = LocalDateTime.now(ZoneOffset.UTC);
        LocalDateTime nextDeadline = request.deadline();
        boolean deadlineChanged = !Objects.equals(assignment.getDeadline(), nextDeadline);
        if ("PUBLISHED".equals(assignment.getStatus()) && deadlineChanged) {
            if (nextDeadline != null) {
                if (nextDeadline.getYear() < 1000 || nextDeadline.getYear() > 9999) {
                    throw new AuthService.ApiException(400, "截止时间超出支持的范围");
                }
                if (!nextDeadline.isAfter(now)) {
                    throw new AuthService.ApiException(400, "新的截止时间必须晚于当前时间");
                }
            } else if (teachingMapper.countDeadlineDependents(id) > 0) {
                throw new AuthService.ApiException(409, "已有班级题解或投稿依赖截止时间，无法清除，请设置新的截止时间");
            }
        }
        assignment.setChapterId(request.chapterId());
        assignment.setTitle(request.title().trim());
        assignment.setDescription(request.description());
        assignment.setDeadline(nextDeadline);
        assignment.setUpdatedAt(now);
        teachingMapper.updateAssignment(assignment);
        teachingMapper.removeAssignmentProblems(id);
        addAssignmentProblems(id, request.problemIds(), request.problemScores());
        if ("PUBLISHED".equals(assignment.getStatus()) && deadlineChanged && nextDeadline != null) {
            teachingMapper.pushForwardSolutionAvailability(id, nextDeadline);
        }
        return toAssignmentDto(assignment, userId, role);
    }

    private void validateAssignmentContent(ClassGroup group, Long chapterId, List<Long> problemIds, Long userId, String role) {
        if (chapterId != null) {
            Chapter chapter = teachingMapper.findChapter(chapterId);
            if (chapter == null || !chapter.getCourseId().equals(group.getCourseId())) {
                throw new AuthService.ApiException(400, "章节不属于作业班级的课程");
            }
        }
        if (problemIds.stream().distinct().count() != problemIds.size()) {
            throw new AuthService.ApiException(400, "作业题目不能重复");
        }
        for (Long problemId : problemIds) {
            Problem problem = problemMapper.findById(problemId);
            if (problem == null || !visibleInAssignment(problem, "STUDENT")
                    || (!"public".equals(problem.getVisibility()) && !"ADMIN".equals(role)
                    && !userId.equals(problem.getCreatedBy()))) {
                throw new AuthService.ApiException(400, "题目不存在或不可用于该作业");
            }
        }
    }

    private void addAssignmentProblems(Long id, List<Long> problemIds, List<AssignmentProblemScoreRequest> scoreRequests) {
        Map<Long, Integer> customScores = new LinkedHashMap<>();
        if (scoreRequests != null) {
            for (AssignmentProblemScoreRequest item : scoreRequests) {
                if (item.problemId() != null && item.score() != null) {
                    customScores.put(item.problemId(), item.score());
                }
            }
        }
        int total = problemIds.size();
        int order = 1;
        for (Long problemId : problemIds) {
            int defaultScore = total >= 100 ? 1
                    : (order > total - (100 % total) ? (100 / total) + 1 : (100 / total));
            int score = customScores.getOrDefault(problemId, defaultScore);
            teachingMapper.addAssignmentProblem(id, problemId, order++, score);
        }
    }

    @Transactional
    public AssignmentDto publishAssignment(Long id, Long userId, String role) {
        Assignment assignment = lockAssignment(id);
        requireActiveClass(assignment.getClassId(), userId, role);
        if ("PUBLISHED".equals(assignment.getStatus())) return toAssignmentDto(assignment, userId, role);
        if (!"DRAFT".equals(assignment.getStatus())) throw new AuthService.ApiException(409, "作业已关闭");
        // 草稿保存后题目可能被隐藏，发布时要按学生的可见范围重新检查。
        List<Problem> problems = teachingMapper.listAssignmentProblems(id);
        if (problems.isEmpty() || problems.stream().anyMatch(p -> !visibleInAssignment(p, "STUDENT"))) {
            throw new AuthService.ApiException(400, "作业须包含可见题目");
        }
        assignment.setStatus("PUBLISHED");
        assignment.setUpdatedAt(LocalDateTime.now(ZoneOffset.UTC));
        teachingMapper.updateAssignment(assignment);
        return toAssignmentDto(assignment, userId, role);
    }

    @Transactional
    public AssignmentDto updateAssignmentDeadline(Long id, AssignmentDeadlineRequest request, Long userId, String role) {
        Assignment assignment = lockAssignment(id);
        requireActiveClass(assignment.getClassId(), userId, role);
        if ("CLOSED".equals(assignment.getStatus())) {
            throw new AuthService.ApiException(409, "作业已关闭，无法修改截止时间");
        }
        LocalDateTime now = LocalDateTime.now(ZoneOffset.UTC);
        LocalDateTime nextDeadline = request.deadline();
        if (nextDeadline != null) {
            if (nextDeadline.getYear() < 1000 || nextDeadline.getYear() > 9999) {
                throw new AuthService.ApiException(400, "截止时间超出支持的范围");
            }
            if (!nextDeadline.isAfter(now)) {
                throw new AuthService.ApiException(400, "新的截止时间必须晚于当前时间");
            }
        } else if (teachingMapper.countDeadlineDependents(id) > 0) {
            throw new AuthService.ApiException(409, "已有班级题解或投稿依赖截止时间，无法清除，请设置新的截止时间");
        }
        assignment.setDeadline(nextDeadline);
        assignment.setUpdatedAt(now);
        teachingMapper.updateAssignment(assignment);
        if (nextDeadline != null) {
            teachingMapper.pushForwardSolutionAvailability(id, nextDeadline);
        }
        return toAssignmentDto(assignment, userId, role);
    }

    private Assignment lockAssignment(Long id) {
        Assignment assignment = teachingMapper.lockAssignment(id);
        if (assignment == null) throw new AuthService.ApiException(404, "作业不存在");
        return assignment;
    }

    void requireAssignmentManagement(Long id, Long userId, String role) {
        Assignment assignment = teachingMapper.findAssignment(id);
        if (assignment == null) throw new AuthService.ApiException(404, "作业不存在");
        requireClassManage(assignment.getClassId(), userId, role);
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
        return problemService.detail(requireVisibleAssignmentProblem(assignmentId, problemId, role), userId, role);
    }

    Problem requireVisibleAssignmentProblem(Long assignmentId, Long problemId, String role) {
        return teachingMapper.listAssignmentProblems(assignmentId).stream()
                .filter(p -> p.getId().equals(problemId) && visibleInAssignment(p, role))
                .findFirst().orElseThrow(() -> new AuthService.ApiException(404, "作业题目不存在"));
    }

    @Transactional(readOnly = true)
    public AssignmentStatisticsDto statistics(Long id, Long userId, String role) {
        Assignment assignment = teachingMapper.findAssignment(id);
        if (assignment == null) throw new AuthService.ApiException(404, "作业不存在");
        requireClassManage(assignment.getClassId(), userId, role);
        long students = teachingMapper.countStudents(assignment.getClassId());
        long submissions = teachingMapper.countSubmissions(id);
        long accepted = teachingMapper.countAcceptedStudents(id);
        double rate = students == 0 ? 0 : accepted * 100.0 / students;
        return new AssignmentStatisticsDto(id, students, submissions, accepted, rate);
    }

    public List<AssignmentStudentProgress> assignmentStudentProgress(Long id, Long userId, String role) {
        requireAssignmentManagement(id, userId, role);
        return teachingMapper.assignmentStudentProgress(id);
    }

    public Assignment requireStudentAssignment(Long id, Long userId, boolean practice, LocalDateTime submittedAt) {
        Assignment assignment = teachingMapper.findAssignment(id);
        if (assignment == null || "DRAFT".equals(assignment.getStatus())) {
            throw new AuthService.ApiException(404, "作业不存在或未发布");
        }
        if (teachingMapper.isClassStudent(assignment.getClassId(), userId) == 0) {
            throw new AuthService.ApiException(403, "不属于该作业班级");
        }
        // 截止时刻起只允许课后练习，防止补交改变正式作业统计。
        boolean closed = "CLOSED".equals(assignment.getStatus()) || assignment.getDeadline() != null
                && !assignment.getDeadline().isAfter(submittedAt);
        if (closed && !practice) {
            throw new AuthService.ApiException(409, "作业已截止");
        }
        if (!closed && practice) throw new AuthService.ApiException(409, "作业截止后才可单独练习");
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
        Map<Long, Integer> rawScores = new LinkedHashMap<>();
        List<AssignmentProblemScore> scoreRows = teachingMapper.listAssignmentProblemScores(assignment.getId());
        if (scoreRows != null) {
            for (AssignmentProblemScore row : scoreRows) {
                rawScores.put(row.problemId(), row.score());
            }
        }
        Map<Long, Integer> visibleScores = new LinkedHashMap<>();
        int totalScore = 0;
        for (ProblemDto p : problems) {
            int s = rawScores.getOrDefault(p.id(), 10);
            visibleScores.put(p.id(), s);
            totalScore += s;
        }
        Map<Long, String> progress = "STUDENT".equals(role) ? teachingMapper.assignmentProgress(assignment.getId(), userId)
                .stream().collect(Collectors.toMap(AssignmentProblemProgress::problemId, AssignmentProblemProgress::status)) : null;
        return new AssignmentDto(assignment.getId(), assignment.getClassId(), assignment.getChapterId(),
                assignment.getTitle(), assignment.getDescription(), assignment.getStatus(),
                assignment.getDeadline(), assignment.getCreatedBy(), assignment.getCreatedAt(),
                problems, progress, visibleScores, totalScore);
    }

    private boolean visibleInAssignment(Problem problem, String role) {
        return !"STUDENT".equals(role) || "public".equals(problem.getVisibility()) || "class".equals(problem.getVisibility());
    }

    Assignment requireAssignmentAccess(Long id, Long userId, String role) {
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

    private Course requireCourseManage(Long courseId, Long userId, String role) {
        Course course = teachingMapper.findCourse(courseId);
        if (course == null) throw new AuthService.ApiException(404, "课程不存在");
        if (!"ADMIN".equals(role) && !course.getTeacherId().equals(userId)) {
            throw new AuthService.ApiException(403, "无权管理该课程");
        }
        return course;
    }

    private void requireChapterAccess(Long chapterId, Long userId, String role) {
        Chapter chapter = teachingMapper.findChapter(chapterId);
        if (chapter == null) throw new AuthService.ApiException(404, "章节不存在");
        requireCourseAccess(chapter.getCourseId(), userId, role);
    }

    private Chapter requireChapterManage(Long chapterId, Long userId, String role) {
        Chapter chapter = teachingMapper.findChapter(chapterId);
        if (chapter == null) throw new AuthService.ApiException(404, "章节不存在");
        requireCourseManage(chapter.getCourseId(), userId, role);
        return chapter;
    }

    private void requireClassAccess(Long classId, Long userId, String role) {
        ClassGroup group = teachingMapper.findClass(classId);
        if (group == null) throw new AuthService.ApiException(404, "班级不存在");
        if ("ADMIN".equals(role)) return;
        if ("TEACHER".equals(role) && group.getTeacherId().equals(userId)) return;
        if ("STUDENT".equals(role) && teachingMapper.isClassStudent(classId, userId) > 0) return;
        throw new AuthService.ApiException(403, "无权访问该班级");
    }

    private ClassGroup requireClassManage(Long classId, Long userId, String role) {
        return checkManager(teachingMapper.findClass(classId), userId, role);
    }

    private ClassGroup requireActiveClass(Long classId, Long userId, String role) {
        ClassGroup group = checkManager(teachingMapper.lockClass(classId), userId, role);
        if (group.isArchived()) throw new AuthService.ApiException(409, "班级已归档，请先在班级设置中恢复");
        return group;
    }

    private ClassGroup checkManager(ClassGroup group, Long userId, String role) {
        if (group == null) throw new AuthService.ApiException(404, "班级不存在");
        if (!"ADMIN".equals(role) && !("TEACHER".equals(role) && group.getTeacherId().equals(userId))) {
            throw new AuthService.ApiException(403, "无权管理该班级");
        }
        return group;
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
        return new ClassDto(c.getId(), c.getCourseId(), c.getName(), c.getTeacherId(), c.getCreatedAt(),
                c.getDescription(), c.getSemester(), c.getAnnouncement(), c.isArchived());
    }
}
