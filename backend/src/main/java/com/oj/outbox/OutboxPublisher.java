package com.oj.outbox;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.oj.config.RabbitConfig;
import com.oj.entity.OutboxEvent;
import com.oj.mapper.OutboxEventMapper;
import com.oj.mongodb.DiagnosticsService;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.amqp.core.MessageDeliveryMode;
import org.springframework.amqp.rabbit.connection.CorrelationData;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

import java.util.Map;
import java.util.UUID;
import java.util.concurrent.TimeUnit;

@Component
public class OutboxPublisher {
    private static final Logger logger = LoggerFactory.getLogger(OutboxPublisher.class);
    private final OutboxEventMapper outboxMapper;
    private final RabbitTemplate rabbitTemplate;
    private final ObjectMapper objectMapper;
    private final DiagnosticsService diagnosticsService;

    public OutboxPublisher(OutboxEventMapper outboxMapper, RabbitTemplate rabbitTemplate, ObjectMapper objectMapper,
                           DiagnosticsService diagnosticsService) {
        this.outboxMapper = outboxMapper;
        this.rabbitTemplate = rabbitTemplate;
        this.objectMapper = objectMapper;
        this.diagnosticsService = diagnosticsService;
    }

    @Scheduled(fixedDelayString = "${app.outbox-poll-ms:3000}")
    public void publishPending() {
        deliverPending(false);
    }

    @Scheduled(fixedDelayString = "${app.outbox-poll-ms:3000}")
    public void publishDiagnostics() {
        deliverPending(true);
    }

    private void deliverPending(boolean diagnostics) {
        for (int i = 0; i < 20; i++) {
            String token = UUID.randomUUID().toString();
            if (outboxMapper.claimPending(token, diagnostics) == 0) return;
            OutboxEvent event = outboxMapper.findClaimed(token);
            if (event == null) continue;
            try {
                if (diagnostics) {
                    JudgeOutbox.Diagnostics report = objectMapper.readValue(event.getPayload(), JudgeOutbox.Diagnostics.class);
                    diagnosticsService.save(report);
                } else {
                    publishToBroker(event);
                }
                outboxMapper.markSent(event.getId(), token);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                return;
            } catch (Exception e) {
                int delay = Math.min(60, 1 << Math.min(6, event.getRetryCount()));
                outboxMapper.markRetry(event.getId(), token, delay);
                logger.warn("Outbox delivery {} failed, retry in {}s: {}", event.getId(), delay, e.getMessage());
            }
        }
    }

    private void publishToBroker(OutboxEvent event) throws Exception {
        Map<?, ?> payload = objectMapper.readValue(event.getPayload(), Map.class);
        boolean deadLetter = JudgeOutbox.FAILED.equals(event.getEventType());
        String exchange = deadLetter ? RabbitConfig.DLX : RabbitConfig.EXCHANGE;
        String routingKey = deadLetter ? RabbitConfig.DLQ_ROUTING_KEY : RabbitConfig.ROUTING_KEY;
        CorrelationData confirmation = new CorrelationData(event.getEventId());
        rabbitTemplate.convertAndSend(exchange, routingKey, payload, message -> {
            message.getMessageProperties().setDeliveryMode(MessageDeliveryMode.PERSISTENT);
            return message;
        }, confirmation);
        var result = confirmation.getFuture().get(5, TimeUnit.SECONDS);
        if (!result.isAck() || confirmation.getReturned() != null) {
            throw new IllegalStateException("RabbitMQ did not confirm routing for " + event.getEventId());
        }
    }
}
