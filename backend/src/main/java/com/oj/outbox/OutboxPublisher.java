package com.oj.outbox;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.oj.entity.OutboxEvent;
import com.oj.mapper.OutboxEventMapper;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

import java.util.Map;

@Component
public class OutboxPublisher {
    private final OutboxEventMapper outboxMapper;
    private final RabbitTemplate rabbitTemplate;
    private final ObjectMapper objectMapper;

    public OutboxPublisher(OutboxEventMapper outboxMapper, RabbitTemplate rabbitTemplate, ObjectMapper objectMapper) {
        this.outboxMapper = outboxMapper;
        this.rabbitTemplate = rabbitTemplate;
        this.objectMapper = objectMapper;
    }

    @Scheduled(fixedDelayString = "${app.outbox-poll-ms:3000}")
    public void publishPending() {
        outboxMapper.resetExpired();
        outboxMapper.claimPending();
        for (OutboxEvent event : outboxMapper.findClaimed()) {
            try {
                Map<String, Object> payload = objectMapper.readValue(event.getPayload(), Map.class);
                rabbitTemplate.convertAndSend("oj.judge.exchange", "judge.execute", payload);
                outboxMapper.markSent(event.getId());
            } catch (Exception e) {
                int delay = Math.min(60, (int) Math.pow(2, event.getRetryCount() == null ? 0 : event.getRetryCount()));
                outboxMapper.markRetry(event.getId(), delay);
                System.err.println("Outbox publish failed for event " + event.getId() + ": " + e.getMessage());
            }
        }
    }
}
