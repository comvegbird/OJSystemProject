package com.oj.redis;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.stereotype.Service;

import java.time.Duration;
import java.util.LinkedHashMap;
import java.util.Map;

@Service
public class RedisService {
    private final StringRedisTemplate redis;
    private final ObjectMapper objectMapper;

    public RedisService(StringRedisTemplate redis, ObjectMapper objectMapper) {
        this.redis = redis;
        this.objectMapper = objectMapper;
    }

    public long incrementRateLimit(Long studentId, int windowSeconds) {
        String key = "oj:rate:submission:" + studentId;
        Long value = redis.opsForValue().increment(key);
        if (value != null && value == 1L) {
            redis.expire(key, Duration.ofSeconds(windowSeconds));
        }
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

    public void putStatus(Long submissionId, String status, long version) {
        try {
            Map<String, Object> payload = new LinkedHashMap<>();
            payload.put("status", status);
            payload.put("version", version);
            payload.put("updatedAt", java.time.Instant.now().toString());
            redis.opsForValue().set(statusKey(submissionId), objectMapper.writeValueAsString(payload),
                    Duration.ofMinutes(10));
        } catch (Exception ignored) {
            // Redis is a cache; MySQL remains authoritative.
        }
    }

    private String statusKey(Long submissionId) {
        return "oj:submission:" + submissionId + ":status";
    }
}
