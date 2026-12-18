package com.oj.judge.api;

import com.oj.judge.dto.ApiResponse;
import com.oj.judge.dto.JobData;
import com.oj.judge.dto.ResultRequest;
import com.oj.judge.dto.StartResult;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;

import java.util.LinkedHashMap;
import java.util.Map;

@Component
public class BackendClient {
    private final RestClient client;

    public BackendClient(@Value("${app.backend-url}") String backendUrl,
                         @Value("${app.judge-token}") String judgeToken) {
        if (judgeToken == null || judgeToken.isBlank() || judgeToken.length() < 32) {
            throw new IllegalStateException("JUDGE_SERVICE_TOKEN must be a private random token of at least 32 characters");
        }
        this.client = RestClient.builder()
                .baseUrl(backendUrl)
                .defaultHeader("X-Judge-Token", judgeToken)
                .defaultHeader("Content-Type", MediaType.APPLICATION_JSON_VALUE)
                .build();
    }

    public JobData getJob(long jobId) {
        return unwrap(client.get()
                .uri("/internal/judge/jobs/{id}", jobId)
                .retrieve()
                .body(new ParameterizedTypeReference<ApiResponse<JobData>>() {
                }));
    }

    public StartResult start(long jobId, int attempt) {
        return unwrap(client.post()
                .uri("/internal/judge/jobs/{id}/start", jobId)
                .body(Map.of("attempt", attempt))
                .retrieve()
                .body(new ParameterizedTypeReference<ApiResponse<StartResult>>() {
                }));
    }

    public void heartbeat(long jobId, String token, Integer passedCases, Integer totalCases) {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("executionToken", token);
        if (passedCases != null && totalCases != null) {
            body.put("passedCases", passedCases);
            body.put("totalCases", totalCases);
        }
        client.post()
                .uri("/internal/judge/jobs/{id}/heartbeat", jobId)
                .body(body)
                .retrieve()
                .toBodilessEntity();
    }

    public void retry(long jobId, String token) {
        client.post()
                .uri("/internal/judge/jobs/{id}/retry", jobId)
                .body(Map.of("executionToken", token))
                .retrieve()
                .toBodilessEntity();
    }

    public void result(long jobId, ResultRequest request) {
        client.post()
                .uri("/internal/judge/jobs/{id}/result", jobId)
                .body(request)
                .retrieve()
                .toBodilessEntity();
    }

    private <T> T unwrap(ApiResponse<T> response) {
        if (response == null) {
            throw new IllegalStateException("empty backend response");
        }
        if (response.code() != 0) {
            throw new IllegalStateException("backend error " + response.code() + ": " + response.message());
        }
        return response.data();
    }
}
