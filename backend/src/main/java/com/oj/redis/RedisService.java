package com.oj.redis;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.data.redis.core.script.DefaultRedisScript;
import org.springframework.stereotype.Service;
import org.springframework.transaction.support.TransactionSynchronization;
import org.springframework.transaction.support.TransactionSynchronizationManager;

import java.time.Duration;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@Service
public class RedisService {
    private static final Duration STATUS_TTL = Duration.ofMinutes(10);
    private static final DefaultRedisScript<List> RATE_LIMIT_SCRIPT = new DefaultRedisScript<>(
            "local n = redis.call('INCR', KEYS[1]); " +
            "if n == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]); end; " +
            "return {n, redis.call('TTL', KEYS[1])}", List.class);

    private static final DefaultRedisScript<Long> STATUS_SCRIPT = new DefaultRedisScript<>(
            "local current = redis.call('GET', KEYS[1]); " +
            "if current then local ok, value = pcall(cjson.decode, current); " +
            "if ok and value['version'] and tonumber(value['version']) > tonumber(ARGV[1]) then return 0; end end; " +
            "redis.call('SET', KEYS[1], ARGV[2], 'EX', ARGV[3]); return 1", Long.class);

    private final StringRedisTemplate redis;
    private final ObjectMapper objectMapper;

    public RedisService(StringRedisTemplate redis, ObjectMapper objectMapper) {
        this.redis = redis;
        this.objectMapper = objectMapper;
    }

    public record RateLimit(long count, long retryAfterSeconds) {}

    public RateLimit incrementRateLimit(Long studentId, int windowSeconds) {
        String key = "oj:rate:submission:" + studentId;
        List<?> result = redis.execute(RATE_LIMIT_SCRIPT, List.of(key), String.valueOf(windowSeconds));
        if (result == null || result.size() != 2) throw new IllegalStateException("Redis rate counter unavailable");
        return new RateLimit(((Number) result.get(0)).longValue(), Math.max(1, ((Number) result.get(1)).longValue()));
    }

    public Map<String, Object> getStatus(Long submissionId) {
        try {
            String json = redis.opsForValue().get(statusKey(submissionId));
            if (json == null) {
                return null;
            }
            return objectMapper.readValue(json, new TypeReference<LinkedHashMap<String, Object>>() {});
        } catch (Exception e) {
            return null;
        }
    }

    public void putStatusAfterCommit(Long submissionId, String status, long version) {
        putStatusAfterCommit(submissionId, status, version, Map.of());
    }

    public void putStatusAfterCommit(Long submissionId, String status, long version, Map<String, Integer> counts) {
        TransactionSynchronizationManager.registerSynchronization(new TransactionSynchronization() {
            @Override
            public void afterCommit() {
                putStatus(submissionId, status, version, counts);
            }
        });
    }

    public void fillStatusIfAbsent(Long submissionId, String status, long version) {
        try {
            redis.opsForValue().setIfAbsent(statusKey(submissionId), statusJson(status, version, Map.of()), STATUS_TTL);
        } catch (Exception ignored) {
            // A cache outage must leave the MySQL result readable.
        }
    }

    private void putStatus(Long submissionId, String status, long version, Map<String, Integer> counts) {
        try {
            redis.execute(STATUS_SCRIPT, List.of(statusKey(submissionId)),
                    String.valueOf(version), statusJson(status, version, counts), String.valueOf(STATUS_TTL.toSeconds()));
        } catch (Exception ignored) {
            // Redis is a cache; MySQL remains authoritative.
        }
    }

    private String statusJson(String status, long version, Map<String, Integer> counts)
            throws com.fasterxml.jackson.core.JsonProcessingException {
        Map<String, Object> payload = new LinkedHashMap<>();
        payload.put("status", status);
        payload.put("version", version);
        payload.put("updatedAt", java.time.Instant.now().toString());
        payload.putAll(counts);
        return objectMapper.writeValueAsString(payload);
    }

    private String statusKey(Long submissionId) {
        return "oj:submission:" + submissionId + ":status";
    }
}
