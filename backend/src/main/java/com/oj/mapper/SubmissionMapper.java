package com.oj.mapper;

import com.oj.dto.ApiDtos.StaffSubmissionItem;
import com.oj.entity.Submission;
import org.apache.ibatis.annotations.*;

import java.util.List;

@Mapper
public interface SubmissionMapper {
    String OWN_FILTER = """
            FROM submission WHERE user_id = #{userId}
            <if test="status != null and status != ''">AND status = #{status}</if>
            <if test="problemId != null">AND problem_id = #{problemId}</if>
            <if test="assignmentId != null">AND assignment_id = #{assignmentId}</if>
            """;
    @Insert("INSERT INTO submission(user_id, problem_id, assignment_id, is_practice, language, code, status, created_at, updated_at) " +
            "VALUES(#{userId}, #{problemId}, #{assignmentId}, #{isPractice}, #{language}, #{code}, #{status}, #{createdAt}, #{updatedAt})")
    @Options(useGeneratedKeys = true, keyProperty = "id")
    int insert(Submission submission);

    @Select("SELECT * FROM submission WHERE id = #{id}")
    Submission findById(@Param("id") Long id);

    @Select("<script>SELECT * " + OWN_FILTER + " ORDER BY created_at DESC, id DESC LIMIT #{limit} OFFSET #{offset}</script>")
    List<Submission> findByUser(@Param("userId") Long userId,
                                @Param("status") String status,
                                @Param("problemId") Long problemId,
                                @Param("assignmentId") Long assignmentId,
                                @Param("offset") long offset,
                                @Param("limit") int limit);

    @Select("<script>SELECT COUNT(*) " + OWN_FILTER + "</script>")
    long countByUser(@Param("userId") Long userId, @Param("status") String status,
                     @Param("problemId") Long problemId, @Param("assignmentId") Long assignmentId);

    String STAFF_FILTER = """
            FROM submission s JOIN app_user u ON u.id = s.user_id JOIN problem p ON p.id = s.problem_id
            WHERE 1=1
            <if test="assignmentId != null">AND s.assignment_id = #{assignmentId} AND s.is_practice = 0</if>
            <if test="status != null">AND s.status = #{status}</if>
            <if test="problemId != null">AND s.problem_id = #{problemId}</if>
            <if test="studentId != null">AND s.user_id = #{studentId}</if>
            <if test="keyword != null and keyword != ''">
                AND (LOCATE(#{keyword}, u.username) > 0 OR LOCATE(#{keyword}, u.display_name) > 0
                     OR LOCATE(#{keyword}, p.title) > 0)
            </if>
            """;

    @Select("""
            <script>
            SELECT s.id, s.user_id, u.username, u.display_name, s.problem_id, p.title AS problem_title,
                   s.assignment_id, s.is_practice, s.language, s.status, s.time_used_ms, s.memory_kb,
                   CASE WHEN #{admin} THEN s.error_message ELSE NULL END AS error_message, s.created_at, s.finished_at
            """ + STAFF_FILTER + " ORDER BY s.created_at DESC, s.id DESC LIMIT #{limit} OFFSET #{offset}</script>")
    List<StaffSubmissionItem> findForStaff(Long assignmentId, String status, Long problemId, Long studentId,
                                            String keyword, boolean admin, long offset, int limit);

    @Select("<script>SELECT COUNT(*) " + STAFF_FILTER + "</script>")
    long countForStaff(Long assignmentId, String status, Long problemId, Long studentId, String keyword);

    @Select("SELECT COUNT(*) FROM submission WHERE problem_id = #{problemId}")
    long countByProblem(Long problemId);

    @Update("UPDATE submission SET status=#{status}, time_used_ms=#{timeUsedMs}, memory_kb=#{memoryKb}, " +
            "sample_results=#{sampleResults}, error_message=#{errorMessage}, started_at=#{startedAt}, finished_at=#{finishedAt}, updated_at=NOW(3) WHERE id=#{id}")
    int updateState(Submission submission);
}
