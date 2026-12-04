package com.oj.mapper;

import com.oj.entity.JudgeJob;
import org.apache.ibatis.annotations.*;

@Mapper
public interface JudgeJobMapper {
    @Insert("INSERT INTO judge_job(submission_id, status, version, execution_token, retry_count, created_at, updated_at) " +
            "VALUES(#{submissionId}, #{status}, #{version}, #{executionToken}, #{retryCount}, #{createdAt}, #{updatedAt})")
    @Options(useGeneratedKeys = true, keyProperty = "id")
    int insert(JudgeJob job);

    @Select("SELECT * FROM judge_job WHERE id = #{id}")
    JudgeJob findById(@Param("id") Long id);

    @Select("SELECT * FROM judge_job WHERE submission_id = #{submissionId}")
    JudgeJob findBySubmissionId(@Param("submissionId") Long submissionId);

    @Update("UPDATE judge_job SET status='RUNNING', execution_token=#{token}, lease_until=DATE_ADD(NOW(3), INTERVAL 5 MINUTE), updated_at=NOW(3) " +
            "WHERE id=#{id} AND status='PENDING'")
    int start(@Param("id") Long id, @Param("token") String token);

    @Update("UPDATE judge_job SET lease_until=DATE_ADD(NOW(3), INTERVAL 5 MINUTE), updated_at=NOW(3) " +
            "WHERE id=#{id} AND execution_token=#{token} AND status='RUNNING'")
    int heartbeat(@Param("id") Long id, @Param("token") String token);

    @Update("UPDATE judge_job SET status=#{status}, version=version+1, lease_until=NULL, updated_at=NOW(3) " +
            "WHERE id=#{id} AND execution_token=#{token} AND status='RUNNING'")
    int complete(@Param("id") Long id, @Param("token") String token, @Param("status") String status);
}
