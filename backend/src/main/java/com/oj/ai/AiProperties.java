package com.oj.ai;

import org.springframework.boot.context.properties.ConfigurationProperties;

import java.net.URI;
import java.time.Duration;
import java.util.Set;

@ConfigurationProperties("app.ai")
public record AiProperties(boolean enabled, String provider, String baseUrl, String model, String apiKey,
                           int timeoutSeconds, int maxTokens, double temperature, int maxRetries, int callLimit) {
    boolean available() {
        if (!enabled || !Set.of("deepseek", "openai-compatible", "mock").contains(provider)
                || model == null || !model.matches("[a-zA-Z0-9._:/-]{1,120}")
                || timeoutSeconds < 1 || timeoutSeconds > 120 || maxTokens < 1 || maxTokens > 2048
                || !(temperature >= 0 && temperature <= 2) || maxRetries < 0 || maxRetries > 1
                || callLimit < 1 || !"mock".equals(provider) && (apiKey == null || !apiKey.matches("[!-~]+"))) {
            return false;
        }
        try {
            URI uri = URI.create(baseUrl);
            return uri.getHost() != null && uri.getUserInfo() == null && uri.getQuery() == null
                    && uri.getFragment() == null && ("https".equals(uri.getScheme())
                    || "mock".equals(provider) && "http".equals(uri.getScheme())
                    && Set.of("mock-model", "localhost", "127.0.0.1").contains(uri.getHost()));
        } catch (RuntimeException e) {
            return false;
        }
    }

    URI endpoint() {
        return URI.create(baseUrl.replaceFirst("/+$", "") + "/chat/completions");
    }

    String scope() {
        return "mock".equals(provider) ? "mock" : "real";
    }

    Duration timeout() {
        return Duration.ofSeconds(timeoutSeconds);
    }

    @Override
    public String toString() {
        return "AI configuration (" + provider + ")";
    }
}
