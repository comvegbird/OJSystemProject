package com.oj.ai;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.atomic.AtomicReference;

import static org.junit.jupiter.api.Assertions.*;

/**
 * AI 模型客户端测试：校验 OpenAI 协议请求格式、用量记录和费用估算。
 */
class ModelClientTest {
    private final ObjectMapper json = new ObjectMapper();

    /** 本地模拟服务应收到正确的消息与参数格式，记录用量，且 mock 配置不发送认证头。 */
    @Test
    void supportsOpenAiWireFormatAndRecordsUsageWithoutSendingMockCredentials() throws Exception {
        var captured = new AtomicReference<JsonNode>();
        var authorization = new AtomicReference<String>();
        HttpServer server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        server.createContext("/v1/chat/completions", exchange -> {
            try (exchange) {
                captured.set(json.readTree(exchange.getRequestBody()));
                authorization.set(exchange.getRequestHeaders().getFirst("Authorization"));
                byte[] response = """
                        {"choices":[{"finish_reason":"stop","message":{"content":"{}"}}],
                         "usage":{"prompt_tokens":30,"prompt_cache_hit_tokens":10,"completion_tokens":5}}
                        """.getBytes(StandardCharsets.UTF_8);
                exchange.sendResponseHeaders(200, response.length);
                exchange.getResponseBody().write(response);
            }
        });
        server.start();
        try {
            var settings = new AiProperties(true, "mock", "http://127.0.0.1:" + server.getAddress().getPort() + "/v1/",
                    "unit-fixture", "not-a-real-credential", 3, 256, 0.3, 1, 1);
            assertTrue(settings.available());
            var reply = new ModelClient(json, settings).call("{\"input\":\"mock\"}");
            assertEquals("SUCCESS", reply.status());
            assertEquals(30, reply.usage().input());
            assertEquals(10, reply.usage().cached());
            assertEquals(5, reply.usage().output());
            assertNull(authorization.get());
            assertEquals(256, captured.get().path("max_tokens").asInt());
            assertEquals("json_object", captured.get().path("response_format").path("type").asText());
            assertEquals("system", captured.get().path("messages").path(0).path("role").asText());
            assertEquals("user", captured.get().path("messages").path(1).path("role").asText());
        } finally {
            server.stop(0);
        }
    }

    /** 已知 DeepSeek 模型按保守峰值费率估算费用，未知用量返回 null。 */
    @Test
    void usesConservativePeakRatesForKnownDeepSeekModel() {
        var settings = new AiProperties(true, "deepseek", "https://api.deepseek.com",
                "deepseek-flash", "test-only", 60, 2048, 0.3, 1, 10);
        assertEquals(new BigDecimal("0.000319200"), new ModelClient.Usage(1000, 200, 65).estimate(settings));
        assertNull(ModelClient.Usage.UNKNOWN.estimate(settings));
    }
}
