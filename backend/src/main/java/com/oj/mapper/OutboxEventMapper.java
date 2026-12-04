package com.oj.mapper;

import com.oj.entity.OutboxEvent;
import org.apache.ibatis.annotations.*;

import java.util.List;

@Mapper
public interface OutboxEventMapper {
    @Insert("INSERT INTO outbox_event(event_id, event_type, aggregate_id, payload, status, retry_count, next_retry_at, created_at) " +
            "VALUES(#{eventId}, #{eventType}, #{aggregateId}, #{payload}, #{status}, #{retryCount}, #{nextRetryAt}, #{createdAt})")
    int insert(OutboxEvent event);

    @Select("SELECT * FROM outbox_event WHERE status='PENDING' AND next_retry_at <= NOW(3) ORDER BY id LIMIT 20")
    List<OutboxEvent> findPending();

    @Update("UPDATE outbox_event SET status='SENT', published_at=NOW(3) WHERE id=#{id}")
    int markSent(@Param("id") Long id);

    @Update("UPDATE outbox_event SET status='PENDING', retry_count=retry_count+1, next_retry_at=DATE_ADD(NOW(3), INTERVAL #{delaySeconds} SECOND) WHERE id=#{id}")
    int markRetry(@Param("id") Long id, @Param("delaySeconds") int delaySeconds);
}
