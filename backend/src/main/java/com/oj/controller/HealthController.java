package com.oj.controller;

import com.oj.dto.ApiDtos.*;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/health")
public class HealthController {
    private final JdbcTemplate jdbcTemplate;
    private final StringRedisTemplate redis;
    private final MongoTemplate mongo;
    private final RabbitTemplate rabbit;

    public HealthController(JdbcTemplate jdbcTemplate, StringRedisTemplate redis,
                            MongoTemplate mongo, RabbitTemplate rabbit) {
        this.jdbcTemplate = jdbcTemplate;
        this.redis = redis;
        this.mongo = mongo;
        this.rabbit = rabbit;
    }

    @GetMapping
    public ApiResponse<HealthDto> health() {
        return ApiResponse.ok(checkServices());
    }

    @GetMapping("/ready")
    public ResponseEntity<ApiResponse<HealthDto>> readiness() {
        HealthDto health = checkServices();
        HttpStatus status = "UP".equals(health.status()) ? HttpStatus.OK : HttpStatus.SERVICE_UNAVAILABLE;
        return ResponseEntity.status(status).body(ApiResponse.ok(health));
    }

    private HealthDto checkServices() {
        String sql = db();
        String cache = redis();
        String documents = mongo();
        String broker = rabbit();
        boolean ready = "UP".equals(sql) && "UP".equals(cache) && "UP".equals(documents) && "UP".equals(broker);
        return new HealthDto(ready ? "UP" : "DOWN", sql, cache, documents, broker);
    }

    private String db() {
        try { jdbcTemplate.queryForObject("SELECT 1", Integer.class); return "UP"; }
        catch (Exception e) { return "DOWN"; }
    }

    private String redis() {
        try (var connection = redis.getConnectionFactory().getConnection()) { connection.ping(); return "UP"; }
        catch (Exception e) { return "DOWN"; }
    }

    private String mongo() {
        try { mongo.getDb().runCommand(new org.bson.Document("ping", 1)); return "UP"; }
        catch (Exception e) { return "DOWN"; }
    }

    private String rabbit() {
        try { rabbit.execute(channel -> channel); return "UP"; }
        catch (Exception e) { return "DOWN"; }
    }
}
