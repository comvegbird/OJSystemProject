package com.oj.mapper;

import com.oj.entity.OutboxEvent;
import org.apache.ibatis.annotations.*;

@Mapper
public interface OutboxEventMapper {
    @Insert("INSERT INTO outbox_event(event_id, event_type, aggregate_id, payload, status, retry_count, next_retry_at, created_at) " +
            "VALUES(#{eventId}, #{eventType}, #{aggregateId}, #{payload}, #{status}, #{retryCount}, #{nextRetryAt}, #{createdAt})")
    int insert(OutboxEvent event);

    @Update("""
            UPDATE outbox_event
            SET status='SENDING', claim_token=#{token}, locked_until=DATE_ADD(UTC_TIMESTAMP(3), INTERVAL 2 MINUTE)
            WHERE ((status='PENDING' AND next_retry_at <= UTC_TIMESTAMP(3))
                OR (status='SENDING' AND locked_until <= UTC_TIMESTAMP(3)))
              AND (event_type='JUDGE_DIAGNOSTICS') = #{diagnostics}
            ORDER BY id LIMIT 1
            """)
    int claimPending(@Param("token") String token, @Param("diagnostics") boolean diagnostics);

    @Select("SELECT * FROM outbox_event WHERE claim_token=#{token}")
    OutboxEvent findClaimed(@Param("token") String token);

    @Update("""
            UPDATE outbox_event SET status='SENT', claim_token=NULL, locked_until=NULL, published_at=UTC_TIMESTAMP(3)
            WHERE id=#{id} AND claim_token=#{token}
            """)
    int markSent(@Param("id") Long id, @Param("token") String token);

    @Update("""
            UPDATE outbox_event SET status='PENDING', claim_token=NULL, locked_until=NULL,
                retry_count=retry_count+1, next_retry_at=DATE_ADD(UTC_TIMESTAMP(3), INTERVAL #{delaySeconds} SECOND)
            WHERE id=#{id} AND claim_token=#{token}
            """)
    int markRetry(@Param("id") Long id, @Param("token") String token, @Param("delaySeconds") int delaySeconds);
}
