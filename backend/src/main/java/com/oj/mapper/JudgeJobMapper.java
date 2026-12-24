package com.oj.mapper;

import com.oj.entity.JudgeJob;
import org.apache.ibatis.annotations.*;

import java.util.List;

@Mapper
public interface JudgeJobMapper {
    @Insert("INSERT INTO judge_job(submission_id, status, version, execution_token, retry_count, created_at, updated_at) " +
            "VALUES(#{submissionId}, #{status}, #{version}, #{executionToken}, #{retryCount}, #{createdAt}, #{updatedAt})")
    @Options(useGeneratedKeys = true, keyProperty = "id")
    int insert(JudgeJob job);

    @Select("SELECT * FROM judge_job WHERE id = #{id}")
    JudgeJob findById(@Param("id") Long id);

    @Select("SELECT * FROM judge_job WHERE id=#{id} FOR UPDATE")
    JudgeJob lockById(@Param("id") Long id);

    @Select("""
            SELECT * FROM judge_job WHERE status='RUNNING' AND lease_until <= UTC_TIMESTAMP(3)
            ORDER BY lease_until, id LIMIT 20 FOR UPDATE SKIP LOCKED
            """)
    List<JudgeJob> lockExpired();

    @Select("SELECT * FROM judge_job WHERE submission_id = #{submissionId}")
    JudgeJob findBySubmissionId(@Param("submissionId") Long submissionId);

    @Update("""
            UPDATE judge_job SET status='RUNNING', execution_token=#{token}, version=version+1,
                lease_until=DATE_ADD(UTC_TIMESTAMP(3), INTERVAL #{leaseSeconds} SECOND), updated_at=UTC_TIMESTAMP(3)
            WHERE id=#{id}
            """)
    int start(@Param("id") Long id, @Param("token") String token, @Param("leaseSeconds") int leaseSeconds);

    @Update("""
            UPDATE judge_job SET lease_until=DATE_ADD(UTC_TIMESTAMP(3), INTERVAL #{leaseSeconds} SECOND), updated_at=UTC_TIMESTAMP(3)
            WHERE id=#{id} AND execution_token=#{token} AND status='RUNNING' AND lease_until > UTC_TIMESTAMP(3)
            """)
    int heartbeat(@Param("id") Long id, @Param("token") String token, @Param("leaseSeconds") int leaseSeconds);

    @Update("""
            UPDATE judge_job SET status=#{status}, version=version+1, lease_until=NULL, updated_at=UTC_TIMESTAMP(3)
            WHERE id=#{id} AND lease_until > UTC_TIMESTAMP(3)
            """)
    int complete(@Param("id") Long id, @Param("status") String status);

    @Update("""
            UPDATE judge_job SET status=#{status}, version=version+1, lease_until=NULL, execution_token=NULL,
                retry_count=retry_count+1, updated_at=UTC_TIMESTAMP(3) WHERE id=#{id}
            """)
    int recordFailure(@Param("id") Long id, @Param("status") String status);
}
