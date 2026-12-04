package com.oj.mapper;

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

    @Update("UPDATE submission SET status=#{status}, time_used_ms=#{timeUsedMs}, memory_kb=#{memoryKb}, " +
            "sample_results=#{sampleResults}, error_message=#{errorMessage}, started_at=#{startedAt}, finished_at=#{finishedAt}, updated_at=NOW(3) WHERE id=#{id}")
    int updateState(Submission submission);
}
