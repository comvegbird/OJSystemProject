package com.oj.mapper;

import com.oj.entity.Submission;
import org.apache.ibatis.annotations.*;

import java.util.List;

@Mapper
public interface SubmissionMapper {
    @Insert("INSERT INTO submission(user_id, problem_id, assignment_id, is_practice, language, code, status, created_at, updated_at) " +
            "VALUES(#{userId}, #{problemId}, #{assignmentId}, #{isPractice}, #{language}, #{code}, #{status}, #{createdAt}, #{updatedAt})")
    @Options(useGeneratedKeys = true, keyProperty = "id")
    int insert(Submission submission);

    @Select("SELECT * FROM submission WHERE id = #{id}")
    Submission findById(@Param("id") Long id);

    @Select("SELECT * FROM submission WHERE user_id = #{userId} ORDER BY created_at DESC, id DESC LIMIT #{limit} OFFSET #{offset}")
    List<Submission> findByUser(@Param("userId") Long userId,
                                @Param("offset") int offset,
                                @Param("limit") int limit);

    @Select("SELECT COUNT(*) FROM submission WHERE user_id = #{userId}")
    long countByUser(@Param("userId") Long userId);

    @Update("UPDATE submission SET status=#{status}, time_used_ms=#{timeUsedMs}, memory_kb=#{memoryKb}, " +
            "sample_results=#{sampleResults}, error_message=#{errorMessage}, started_at=#{startedAt}, finished_at=#{finishedAt}, updated_at=NOW(3) WHERE id=#{id}")
    int updateState(Submission submission);
}
