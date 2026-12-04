package com.oj.mapper;

import com.oj.entity.OutboxEvent;
import org.apache.ibatis.annotations.*;

import java.util.List;

@Mapper
public interface OutboxEventMapper {
    @Insert("INSERT INTO outbox_event(event_id, event_type, aggregate_id, payload, status, retry_count, next_retry_at, created_at) " +
            "VALUES(#{eventId}, #{eventType}, #{aggregateId}, #{payload}, #{status}, #{retryCount}, #{nextRetryAt}, #{createdAt})")
    int insert(OutboxEvent event);

    @Update("UPDATE outbox_event SET status='SENDING', locked_until=DATE_ADD(NOW(3), INTERVAL 2 MINUTE) " +
            "WHERE status='PENDING' AND next_retry_at <= NOW(3) ORDER BY id LIMIT 20")
    int claimPending();

    @Select("SELECT * FROM outbox_event WHERE status='SENDING' AND locked_until > NOW(3) ORDER BY id")
    List<OutboxEvent> findClaimed();

    @Update("UPDATE outbox_event SET status='PENDING', locked_until=NULL WHERE status='SENDING' AND locked_until <= NOW(3)")
    int resetExpired();

    @Update("UPDATE outbox_event SET status='SENT', locked_until=NULL, published_at=NOW(3) WHERE id=#{id}")
    int markSent(@Param("id") Long id);

    @Update("UPDATE outbox_event SET status='PENDING', locked_until=NULL, retry_count=retry_count+1, next_retry_at=DATE_ADD(NOW(3), INTERVAL #{delaySeconds} SECOND) WHERE id=#{id}")
    int markRetry(@Param("id") Long id, @Param("delaySeconds") int delaySeconds);
}
