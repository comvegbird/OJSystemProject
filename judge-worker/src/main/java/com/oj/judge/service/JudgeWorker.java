package com.oj.judge.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.oj.judge.api.BackendClient;
import com.oj.judge.config.RabbitConfig;
import com.oj.judge.docker.DockerExecutor;
import com.oj.judge.dto.JobData;
import com.oj.judge.dto.ResultRequest;
import com.oj.judge.dto.StartResult;
import com.rabbitmq.client.Channel;
import jakarta.annotation.PreDestroy;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClientResponseException;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.ScheduledFuture;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;

@Component
public class JudgeWorker {
    private static final Logger log = LoggerFactory.getLogger(JudgeWorker.class);
    private static final int MAX_ERROR_MESSAGE = 500;

    private enum Outcome {ACK, REJECT, REQUEUE}

    private interface ProgressPublisher {
        void publish(int passed, int total);
    }

    private record ParsedMessage(long jobId, int attempt) {
    }

    private record JudgeOutcome(String status, Integer timeUsedMs, Integer memoryKb,
                                List<Map<String, Object>> samples,
                                List<Map<String, Object>> diagnostics,
                                String errorMessage) {
    }

    private final BackendClient backend;
    private final DockerExecutor docker;
    private final ObjectMapper objectMapper;
    private final ScheduledExecutorService heartbeatExecutor = Executors.newScheduledThreadPool(2, runnable -> {
        Thread thread = new Thread(runnable, "judge-heartbeat");
        thread.setDaemon(true);
        return thread;
    });

    public JudgeWorker(BackendClient backend, DockerExecutor docker, ObjectMapper objectMapper) {
        this.backend = backend;
        this.docker = docker;
        this.objectMapper = objectMapper;
    }

    @RabbitListener(queues = RabbitConfig.QUEUE, containerFactory = "judgeListenerContainerFactory")
    public void onMessage(Message message, Channel channel) throws IOException {
        long deliveryTag = message.getMessageProperties().getDeliveryTag();
        Outcome outcome;
        try {
            outcome = handle(message.getBody());
        } catch (Exception e) {
            log.warn("Unexpected judge delivery failure: {}", e.getMessage(), e);
            outcome = Outcome.REQUEUE;
        }
        if (outcome == Outcome.REQUEUE) {
            try {
                Thread.sleep(3000);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
        }
        try {
            switch (outcome) {
                case ACK -> channel.basicAck(deliveryTag, false);
                case REJECT -> channel.basicNack(deliveryTag, false, false);
                case REQUEUE -> channel.basicNack(deliveryTag, false, true);
            }
        } catch (Exception e) {
            log.info("Broker connection closed before delivery acknowledgement");
        }
    }

    private Outcome handle(byte[] body) {
        ParsedMessage message;
        try {
            message = parse(body);
        } catch (Exception e) {
            log.warn("Rejecting malformed judge delivery");
            return Outcome.REJECT;
        }
        long jobId = message.jobId();
        int attempt = message.attempt();

        StartResult start;
        try {
            start = backend.start(jobId, attempt);
        } catch (RestClientResponseException e) {
            int status = e.getStatusCode().value();
            if (status == 400 || status == 404) {
                log.warn("Judge start rejected for job={} attempt={} with HTTP {}", jobId, attempt, status);
                return Outcome.REJECT;
            }
            log.warn("Judge start failed for job={} attempt={} with HTTP {}", jobId, attempt, status);
            return Outcome.REQUEUE;
        } catch (Exception e) {
            log.warn("Judge start could not reach backend for job={} attempt={}", jobId, attempt);
            return Outcome.REQUEUE;
        }
        String token = start == null ? null : start.executionToken();
        if (token == null || token.isBlank()) {
            log.info("Ignored duplicate or stale delivery for job={} attempt={}", jobId, attempt);
            return Outcome.ACK;
        }

        AtomicBoolean lostLease = new AtomicBoolean(false);
        ScheduledFuture<?> heartbeat = scheduleHeartbeat(jobId, token, start.leaseSeconds(), lostLease);
        try {
            JobData task = backend.getJob(jobId);
            JudgeOutcome outcome = judge(task, lostLease,
                    (passed, total) -> publishProgress(jobId, token, passed, total, lostLease));
            if (outcome != null && !lostLease.get()) {
                String samples = objectMapper.writeValueAsString(outcome.samples());
                String diagnostics = objectMapper.writeValueAsString(Map.of("testCases", outcome.diagnostics()));
                backend.result(jobId, new ResultRequest(jobId, token, outcome.status(),
                        outcome.timeUsedMs(), outcome.memoryKb(), samples,
                        outcome.errorMessage(), diagnostics));
                log.info("Completed job={} attempt={} verdict={}", jobId, attempt, outcome.status());
            }
            return Outcome.ACK;
        } catch (RestClientResponseException e) {
            int status = e.getStatusCode().value();
            if (status == 409) {
                log.info("Lease lost for job={} attempt={}, acknowledging delivery", jobId, attempt);
                return Outcome.ACK;
            }
            log.warn("Judge API failed for job={} with HTTP {}", jobId, status);
            return retryJob(jobId, token);
        } catch (Exception e) {
            log.warn("Judge execution failed for job={}: {}", jobId, e.getClass().getSimpleName());
            return retryJob(jobId, token);
        } finally {
            heartbeat.cancel(false);
        }
    }

    private ParsedMessage parse(byte[] body) throws Exception {
        JsonNode root = objectMapper.readTree(body);
        if (root == null || !root.isObject()) throw new IllegalArgumentException("message must be an object");
        JsonNode jobNode = root.get("jobId");
        if (jobNode == null || !jobNode.isIntegralNumber() || jobNode.asLong() <= 0) {
            throw new IllegalArgumentException("invalid jobId");
        }
        int attempt = 0;
        JsonNode attemptNode = root.get("attempt");
        if (attemptNode != null) {
            if (!attemptNode.isIntegralNumber() || !attemptNode.canConvertToInt() || attemptNode.asInt() < 0) {
                throw new IllegalArgumentException("invalid attempt");
            }
            attempt = attemptNode.asInt();
        }
        return new ParsedMessage(jobNode.asLong(), attempt);
    }

    private Outcome retryJob(long jobId, String token) {
        try {
            backend.retry(jobId, token);
            return Outcome.ACK;
        } catch (RestClientResponseException e) {
            int status = e.getStatusCode().value();
            return status == 404 || status == 409 ? Outcome.ACK : Outcome.REQUEUE;
        } catch (Exception e) {
            return Outcome.REQUEUE;
        }
    }

    private ScheduledFuture<?> scheduleHeartbeat(long jobId, String token, Integer leaseSeconds,
                                                 AtomicBoolean lostLease) {
        long lease = leaseSeconds == null || leaseSeconds <= 0 ? 300 : leaseSeconds;
        long intervalMs = Math.max(1000L, Math.min(60_000L, lease * 1000L / 3L));
        return heartbeatExecutor.scheduleAtFixedRate(() -> {
            if (lostLease.get()) return;
            try {
                backend.heartbeat(jobId, token, null, null);
            } catch (RestClientResponseException e) {
                int status = e.getStatusCode().value();
                if (status == 409) {
                    lostLease.set(true);
                } else {
                    log.warn("Heartbeat rejected for job={} with HTTP {}", jobId, status);
                }
            } catch (Exception e) {
                log.warn("Heartbeat could not reach backend for job={}", jobId);
            }
        }, intervalMs, intervalMs, TimeUnit.MILLISECONDS);
    }

    private void publishProgress(long jobId, String token, int passed, int total, AtomicBoolean lostLease) {
        try {
            backend.heartbeat(jobId, token, passed, total);
        } catch (RestClientResponseException e) {
            int status = e.getStatusCode().value();
            if (status == 409) {
                lostLease.set(true);
            } else {
                log.warn("Progress rejected for job={} with HTTP {}", jobId, status);
            }
        } catch (Exception e) {
            log.warn("Progress could not reach backend for job={}", jobId);
        }
    }

    private JudgeOutcome judge(JobData task, AtomicBoolean lostLease, ProgressPublisher publisher) {
        if (task.language() == null || !"python".equals(task.language())
                || task.testCases() == null || task.testCases().isEmpty()) {
            throw new IllegalStateException("Judge task has no supported language or test cases");
        }
        List<Integer> times = new ArrayList<>();
        List<Integer> memory = new ArrayList<>();
        List<Map<String, Object>> samples = new ArrayList<>();
        List<Map<String, Object>> diagnostics = new ArrayList<>();
        int totalSamples = (int) task.testCases().stream()
                .filter(testCase -> !Boolean.TRUE.equals(testCase.isHidden()))
                .count();
        int passedSamples = 0;
        String status = "AC";

        for (JobData.TestCase testCase : task.testCases()) {
            if (lostLease.get()) return null;
            DockerExecutor.CaseResult result = docker.execute(task, testCase);
            status = result.status();
            Integer elapsed = result.timeUsedMs();
            if (elapsed != null) times.add(elapsed);
            if (result.memoryKb() != null) memory.add(result.memoryKb());

            Map<String, Object> diagnostic = new LinkedHashMap<>();
            diagnostic.put("caseId", testCase.caseNo());
            diagnostic.put("status", status);
            diagnostic.put("executionTimeMs", elapsed);
            diagnostics.add(diagnostic);

            if (!Boolean.TRUE.equals(testCase.isHidden())) {
                boolean passed = "AC".equals(status);
                if (passed) passedSamples++;
                Map<String, Object> sample = new LinkedHashMap<>();
                sample.put("caseNo", testCase.caseNo());
                sample.put("passed", passed);
                sample.put("timeUsedMs", elapsed);
                samples.add(sample);
                publisher.publish(passedSamples, totalSamples);
            }
            if (!"AC".equals(status)) break;
        }
        Integer maxTime = times.isEmpty() ? null : Collections.max(times);
        Integer maxMemory = memory.isEmpty() ? null : Collections.max(memory);
        String errorMessage = "AC".equals(status) ? null : truncate("Judge result: " + status);
        return new JudgeOutcome(status, maxTime, maxMemory, samples, diagnostics, errorMessage);
    }

    private static String truncate(String value) {
        if (value == null) return null;
        return value.length() <= MAX_ERROR_MESSAGE ? value : value.substring(0, MAX_ERROR_MESSAGE);
    }

    @PreDestroy
    void shutdown() {
        heartbeatExecutor.shutdownNow();
    }
}
