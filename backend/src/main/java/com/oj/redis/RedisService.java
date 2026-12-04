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
    private static final DefaultRedisScript<Long> RATE_LIMIT_SCRIPT = new DefaultRedisScript<>(
            "local n = redis.call('INCR', KEYS[1]); " +
            "if n == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]); end; " +
            "return n", Long.class);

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

    public long incrementRateLimit(Long studentId, int windowSeconds) {
        String key = "oj:rate:submission:" + studentId;
        Long value = redis.execute(RATE_LIMIT_SCRIPT, List.of(key), String.valueOf(windowSeconds));
        return value == null ? Long.MAX_VALUE : value;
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

    private void putStatus(Long submissionId, String status, long version, Map<String, Integer> counts) {
        try {
            Map<String, Object> payload = new LinkedHashMap<>();
            payload.put("status", status);
            payload.put("version", version);
            payload.put("updatedAt", java.time.Instant.now().toString());
            payload.putAll(counts);
            redis.execute(STATUS_SCRIPT, List.of(statusKey(submissionId)),
                    String.valueOf(version), objectMapper.writeValueAsString(payload), "600");
        } catch (Exception ignored) {
            // Redis is a cache; MySQL remains authoritative.
        }
    }

    private String statusKey(Long submissionId) {
        return "oj:submission:" + submissionId + ":status";
    }
}
