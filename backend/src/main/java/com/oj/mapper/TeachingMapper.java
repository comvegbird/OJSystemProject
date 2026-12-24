package com.oj.mapper;

import com.oj.entity.Assignment;
import com.oj.entity.Chapter;
import com.oj.entity.ClassGroup;
import com.oj.entity.Course;
import com.oj.entity.KnowledgePoint;
import com.oj.dto.TeachingDtos.AssignmentProblemProgress;
import com.oj.dto.TeachingDtos.AssignmentProblemScore;
import com.oj.dto.TeachingDtos.AssignmentStudentProgress;
import org.apache.ibatis.annotations.*;

import java.util.List;

@Mapper
public interface TeachingMapper {
    @Select("<script>" +
            "SELECT * FROM course WHERE 1=1 " +
            "<if test='role == \"TEACHER\"'>AND teacher_id = #{userId}</if>" +
            "<if test='role == \"STUDENT\"'>AND id IN (SELECT course_id FROM class_group WHERE id IN (SELECT class_id FROM class_student WHERE student_id = #{userId}))</if>" +
            "ORDER BY id" +
            "</script>")
    List<Course> listCourses(@Param("role") String role, @Param("userId") Long userId);

    @Select("SELECT * FROM course WHERE id = #{id}")
    Course findCourse(@Param("id") Long id);

    @Insert("""
            INSERT INTO course(code, title, description, teacher_id, created_at)
            VALUES(#{code}, #{title}, #{description}, #{teacherId}, #{createdAt})
            """)
    @Options(useGeneratedKeys = true, keyProperty = "id")
    int insertCourse(Course course);

    @Select("SELECT * FROM chapter WHERE course_id = #{courseId} ORDER BY sort_order, id")
    List<Chapter> listChapters(@Param("courseId") Long courseId);

    @Select("SELECT * FROM chapter WHERE id = #{id}")
    Chapter findChapter(@Param("id") Long id);

    @Insert("INSERT INTO chapter(course_id, title, sort_order, created_at) VALUES(#{courseId}, #{title}, #{sortOrder}, #{createdAt})")
    @Options(useGeneratedKeys = true, keyProperty = "id")
    int insertChapter(Chapter chapter);

    @Update("UPDATE chapter SET title=#{title}, sort_order=#{sortOrder} WHERE id=#{id}")
    int updateChapter(Chapter chapter);

    @Select("SELECT * FROM knowledge_point WHERE chapter_id = #{chapterId} ORDER BY id")
    List<KnowledgePoint> listKnowledgePoints(@Param("chapterId") Long chapterId);

    @Select("SELECT * FROM knowledge_point WHERE id = #{id}")
    KnowledgePoint findKnowledgePoint(@Param("id") Long id);

    @Delete("DELETE FROM problem_knowledge_point WHERE problem_id = #{problemId}")
    void removeProblemKnowledgePoints(@Param("problemId") Long problemId);

    @Insert("INSERT INTO problem_knowledge_point(problem_id, knowledge_point_id) VALUES(#{problemId}, #{pointId})")
    void addProblemKnowledgePoint(@Param("problemId") Long problemId, @Param("pointId") Long pointId);

    @Select("SELECT knowledge_point_id FROM problem_knowledge_point WHERE problem_id=#{id} ORDER BY knowledge_point_id")
    List<Long> listProblemKnowledgePointIds(Long id);

    @Insert("INSERT INTO knowledge_point(chapter_id, title, description, created_at) VALUES(#{chapterId}, #{title}, #{description}, #{createdAt})")
    @Options(useGeneratedKeys = true, keyProperty = "id")
    int insertKnowledgePoint(KnowledgePoint knowledgePoint);

    @Update("UPDATE knowledge_point SET title=#{title}, description=#{description} WHERE id=#{id}")
    int updateKnowledgePoint(KnowledgePoint knowledgePoint);

    @Delete("DELETE FROM knowledge_point WHERE id = #{id}")
    int deleteKnowledgePoint(@Param("id") Long id);

    @Select("<script>" +
            "SELECT * FROM class_group WHERE 1=1 " +
            "<if test='role == \"TEACHER\"'>AND teacher_id = #{userId}</if>" +
            "<if test='role == \"STUDENT\"'>AND id IN (SELECT class_id FROM class_student WHERE student_id = #{userId})</if>" +
            "ORDER BY id" +
            "</script>")
    List<ClassGroup> listClasses(@Param("role") String role, @Param("userId") Long userId);

    @Select("SELECT * FROM class_group WHERE id = #{id}")
    ClassGroup findClass(@Param("id") Long id);

    @Select("SELECT * FROM class_group WHERE id = #{id} FOR UPDATE")
    ClassGroup lockClass(@Param("id") Long id);

    @Insert("""
            INSERT INTO class_group(course_id, name, teacher_id, created_at, description, semester, announcement)
            VALUES(#{courseId}, #{name}, #{teacherId}, #{createdAt}, #{description}, #{semester}, #{announcement})
            """)
    @Options(useGeneratedKeys = true, keyProperty = "id")
    int insertClass(ClassGroup classGroup);

    @Update("""
            UPDATE class_group SET name=#{name}, description=#{description}, semester=#{semester},
                announcement=#{announcement}, archived=#{archived} WHERE id=#{id}
            """)
    int updateClass(ClassGroup classGroup);

    @Select("SELECT u.* FROM app_user u JOIN class_student cs ON cs.student_id = u.id WHERE cs.class_id = #{classId} ORDER BY u.id")
    List<com.oj.entity.User> listStudents(@Param("classId") Long classId);

    @Insert("INSERT INTO class_student(class_id, student_id) VALUES(#{classId}, #{studentId})")
    int addStudent(@Param("classId") Long classId, @Param("studentId") Long studentId);

    @Delete("DELETE FROM class_student WHERE class_id = #{classId} AND student_id = #{studentId}")
    int removeStudent(@Param("classId") Long classId, @Param("studentId") Long studentId);

    @Select("SELECT COUNT(*) FROM class_student WHERE class_id = #{classId} AND student_id = #{studentId}")
    int isClassStudent(@Param("classId") Long classId, @Param("studentId") Long studentId);

    @Select("<script>" +
            "SELECT * FROM assignment WHERE 1=1 " +
            "<if test='role == \"TEACHER\"'>AND class_id IN (SELECT id FROM class_group WHERE teacher_id = #{userId})</if>" +
            "<if test='role == \"STUDENT\"'>AND status IN ('PUBLISHED','CLOSED') AND class_id IN (SELECT class_id FROM class_student WHERE student_id = #{userId})</if>" +
            "ORDER BY id DESC" +
            "</script>")
    List<Assignment> listAssignments(@Param("role") String role, @Param("userId") Long userId);

    @Select("SELECT * FROM assignment WHERE id = #{id}")
    Assignment findAssignment(@Param("id") Long id);

    @Select("SELECT * FROM assignment WHERE id = #{id} FOR UPDATE")
    Assignment lockAssignment(@Param("id") Long id);

    @Insert("INSERT INTO assignment(class_id, chapter_id, title, description, status, deadline, created_by, created_at, updated_at) " +
            "VALUES(#{classId}, #{chapterId}, #{title}, #{description}, #{status}, #{deadline}, #{createdBy}, #{createdAt}, #{updatedAt})")
    @Options(useGeneratedKeys = true, keyProperty = "id")
    int insertAssignment(Assignment assignment);

    @Update("UPDATE assignment SET title=#{title}, description=#{description}, chapter_id=#{chapterId}, deadline=#{deadline}, " +
            "status=#{status}, updated_at=UTC_TIMESTAMP(3) WHERE id=#{id}")
    int updateAssignment(Assignment assignment);

    @Select("""
            SELECT (
                (SELECT COUNT(*) FROM reference_solution
                 WHERE assignment_id = #{assignmentId} AND state = 'PUBLISHED')
                + (SELECT COUNT(*) FROM class_showcase cs
                   JOIN submission s ON s.id = cs.submission_id
                   WHERE s.assignment_id = #{assignmentId} AND cs.state <> 'WITHDRAWN')
            )
            """)
    long countDeadlineDependents(@Param("assignmentId") Long assignmentId);

    @Update("""
            UPDATE reference_solution
            SET available_from = #{deadline}
            WHERE assignment_id = #{assignmentId} AND state = 'PUBLISHED' AND available_from < #{deadline}
            """)
    int pushForwardSolutionAvailability(@Param("assignmentId") Long assignmentId,
                                        @Param("deadline") java.time.LocalDateTime deadline);

    @Insert("INSERT INTO assignment_problem(assignment_id, problem_id, sort_order, score) VALUES(#{assignmentId}, #{problemId}, #{sortOrder}, #{score})")
    int addAssignmentProblem(@Param("assignmentId") Long assignmentId, @Param("problemId") Long problemId,
                             @Param("sortOrder") int sortOrder, @Param("score") int score);

    @Select("SELECT problem_id, score FROM assignment_problem WHERE assignment_id = #{assignmentId} ORDER BY sort_order, problem_id")
    List<AssignmentProblemScore> listAssignmentProblemScores(@Param("assignmentId") Long assignmentId);

    @Delete("DELETE FROM assignment_problem WHERE assignment_id = #{assignmentId}")
    void removeAssignmentProblems(@Param("assignmentId") Long assignmentId);

    @Select("SELECT p.* FROM problem p JOIN assignment_problem ap ON ap.problem_id = p.id WHERE ap.assignment_id = #{assignmentId} ORDER BY ap.sort_order, p.id")
    List<com.oj.entity.Problem> listAssignmentProblems(@Param("assignmentId") Long assignmentId);

    @Select("""
            SELECT problem_id, CASE WHEN MAX(status = 'AC') THEN 'AC'
                                      WHEN MAX(status = 'RUNNING') THEN 'RUNNING'
                                      WHEN MAX(status = 'PENDING') THEN 'PENDING'
                                      ELSE 'ATTEMPTED' END AS status
            FROM submission WHERE assignment_id = #{assignmentId} AND user_id = #{userId} AND is_practice = 0
            GROUP BY problem_id
            """)
    List<AssignmentProblemProgress> assignmentProgress(@Param("assignmentId") Long assignmentId, @Param("userId") Long userId);

    @Select("SELECT COUNT(*) FROM class_student WHERE class_id = #{classId}")
    long countStudents(@Param("classId") Long classId);

    @Select("SELECT COUNT(*) FROM submission WHERE assignment_id = #{assignmentId} AND is_practice = 0")
    long countSubmissions(@Param("assignmentId") Long assignmentId);

    @Select("""
            SELECT COUNT(*) FROM (
                SELECT s.user_id
                FROM submission s
                JOIN assignment a ON a.id = s.assignment_id
                JOIN class_student cs ON cs.class_id = a.class_id AND cs.student_id = s.user_id
                JOIN assignment_problem ap ON ap.assignment_id = a.id AND ap.problem_id = s.problem_id
                WHERE s.assignment_id = #{assignmentId} AND s.is_practice = 0 AND s.status = 'AC'
                    AND (a.deadline IS NULL OR s.created_at < a.deadline)
                GROUP BY s.user_id
                HAVING COUNT(DISTINCT s.problem_id) = (
                    SELECT COUNT(*) FROM assignment_problem WHERE assignment_id = #{assignmentId}
                )
            ) completed
            """)
    long countAcceptedStudents(@Param("assignmentId") Long assignmentId);

    @Select("""
            SELECT u.id AS student_id, u.username, u.display_name,
                   COALESCE(ps.accepted_problems, 0) AS accepted_problems,
                   (SELECT COUNT(*) FROM assignment_problem WHERE assignment_id = #{id}) AS total_problems,
                   COALESCE(ps.earned_score, 0) AS earned_score,
                   (SELECT COALESCE(SUM(score), 0) FROM assignment_problem WHERE assignment_id = #{id}) AS total_score
            FROM assignment a
            JOIN class_student cs ON cs.class_id = a.class_id
            JOIN app_user u ON u.id = cs.student_id
            LEFT JOIN (
                SELECT passed.user_id, COUNT(*) AS accepted_problems, SUM(passed.score) AS earned_score
                FROM (
                    SELECT DISTINCT s.user_id, ap.problem_id, ap.score
                    FROM submission s
                    JOIN assignment a2 ON a2.id = s.assignment_id
                    JOIN assignment_problem ap ON ap.assignment_id = a2.id AND ap.problem_id = s.problem_id
                    WHERE a2.id = #{id} AND s.is_practice = 0 AND s.status = 'AC'
                      AND (a2.deadline IS NULL OR s.created_at < a2.deadline)
                ) passed
                GROUP BY passed.user_id
            ) ps ON ps.user_id = u.id
            WHERE a.id = #{id}
            ORDER BY earned_score DESC, accepted_problems DESC, u.id
            """)
    List<AssignmentStudentProgress> assignmentStudentProgress(Long id);
}
