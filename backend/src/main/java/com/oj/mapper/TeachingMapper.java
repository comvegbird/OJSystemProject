package com.oj.mapper;

import com.oj.entity.Assignment;
import com.oj.entity.Chapter;
import com.oj.entity.ClassGroup;
import com.oj.entity.Course;
import com.oj.entity.KnowledgePoint;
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

    @Select("SELECT * FROM chapter WHERE course_id = #{courseId} ORDER BY sort_order, id")
    List<Chapter> listChapters(@Param("courseId") Long courseId);

    @Select("SELECT * FROM knowledge_point WHERE chapter_id = #{chapterId} ORDER BY id")
    List<KnowledgePoint> listKnowledgePoints(@Param("chapterId") Long chapterId);

    @Select("<script>" +
            "SELECT * FROM class_group WHERE 1=1 " +
            "<if test='role == \"TEACHER\"'>AND teacher_id = #{userId}</if>" +
            "<if test='role == \"STUDENT\"'>AND id IN (SELECT class_id FROM class_student WHERE student_id = #{userId})</if>" +
            "ORDER BY id" +
            "</script>")
    List<ClassGroup> listClasses(@Param("role") String role, @Param("userId") Long userId);

    @Select("SELECT * FROM class_group WHERE id = #{id}")
    ClassGroup findClass(@Param("id") Long id);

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
            "<if test='role == \"TEACHER\"'>AND created_by = #{userId}</if>" +
            "<if test='role == \"STUDENT\"'>AND status = 'PUBLISHED' AND class_id IN (SELECT class_id FROM class_student WHERE student_id = #{userId})</if>" +
            "ORDER BY id DESC" +
            "</script>")
    List<Assignment> listAssignments(@Param("role") String role, @Param("userId") Long userId);

    @Select("SELECT * FROM assignment WHERE id = #{id}")
    Assignment findAssignment(@Param("id") Long id);

    @Insert("INSERT INTO assignment(class_id, chapter_id, title, description, status, deadline, created_by, created_at, updated_at) " +
            "VALUES(#{classId}, #{chapterId}, #{title}, #{description}, #{status}, #{deadline}, #{createdBy}, #{createdAt}, #{updatedAt})")
    @Options(useGeneratedKeys = true, keyProperty = "id")
    int insertAssignment(Assignment assignment);

    @Update("UPDATE assignment SET title=#{title}, description=#{description}, chapter_id=#{chapterId}, deadline=#{deadline}, " +
            "status=#{status}, updated_at=NOW(3) WHERE id=#{id}")
    int updateAssignment(Assignment assignment);

    @Insert("INSERT INTO assignment_problem(assignment_id, problem_id, sort_order) VALUES(#{assignmentId}, #{problemId}, #{sortOrder})")
    int addAssignmentProblem(@Param("assignmentId") Long assignmentId, @Param("problemId") Long problemId, @Param("sortOrder") int sortOrder);

    @Select("SELECT p.* FROM problem p JOIN assignment_problem ap ON ap.problem_id = p.id WHERE ap.assignment_id = #{assignmentId} ORDER BY ap.sort_order, p.id")
    List<com.oj.entity.Problem> listAssignmentProblems(@Param("assignmentId") Long assignmentId);

    @Select("SELECT COUNT(*) FROM assignment_problem WHERE assignment_id = #{assignmentId}")
    int countAssignmentProblems(@Param("assignmentId") Long assignmentId);
}
