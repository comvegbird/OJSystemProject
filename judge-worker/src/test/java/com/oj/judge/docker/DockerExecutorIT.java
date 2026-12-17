package com.oj.judge.docker;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.github.dockerjava.api.DockerClient;
import com.github.dockerjava.core.DefaultDockerClientConfig;
import com.github.dockerjava.core.DockerClientConfig;
import com.github.dockerjava.core.DockerClientImpl;
import com.github.dockerjava.httpclient5.ApacheDockerHttpClient;
import com.github.dockerjava.transport.DockerHttpClient;
import com.oj.judge.dto.JobData;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;

import java.time.Duration;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Real Docker checks for W3-E. Disabled by default because CI may not have the
 * judge image or a Docker socket; enable explicitly:
 *
 *   RUN_DOCKER_IT=true ./mvnw test -Dtest=DockerExecutorIT
 */
@EnabledIfEnvironmentVariable(named = "RUN_DOCKER_IT", matches = "true")
class DockerExecutorIT {
    private static final String IMAGE = System.getenv().getOrDefault("JUDGE_IMAGE", "python:3.12.12-slim-bookworm");
    private DockerClient docker;
    private DockerExecutor executor;

    @BeforeEach
    void setUp() {
        DockerClientConfig config = DefaultDockerClientConfig.createDefaultConfigBuilder().build();
        DockerHttpClient http = new ApacheDockerHttpClient.Builder()
                .dockerHost(config.getDockerHost())
                .sslConfig(config.getSSLConfig())
                .connectionTimeout(Duration.ofSeconds(30))
                .responseTimeout(Duration.ofSeconds(300))
                .build();
        docker = DockerClientImpl.getInstance(config, http);
        executor = new DockerExecutor(docker, new ObjectMapper(), IMAGE, "oj-it");
    }

    @AfterEach
    void tearDown() throws Exception {
        if (docker != null) docker.close();
    }

    private JobData job(String code, int timeLimitMs, int memoryLimitKb) {
        return new JobData(1L, 1L, 1L, "A+B", "python", code, timeLimitMs, memoryLimitKb,
                List.of(new JobData.TestCase(1, "1 2\n", "3\n", false)));
    }

    @Test
    void acWaTleReCeAndCleanup() {
        JobData.TestCase test = job("", 1000, 65536).testCases().get(0);

        var ac = executor.execute(job("print(3)\n", 1000, 65536), test);
        assertEquals("AC", ac.status());
        assertNotNull(ac.timeUsedMs());
        assertTrue(ac.timeUsedMs() < 1000, "student runtime must be under 1s");

        var wa = executor.execute(job("print(0)\n", 1000, 65536), test);
        assertEquals("WA", wa.status());

        var tle = executor.execute(job("while True:\n    pass\n", 100, 65536), test);
        assertEquals("TLE", tle.status());

        var re = executor.execute(job("raise RuntimeError('boom')\n", 1000, 65536), test);
        assertEquals("RE", re.status());

        var ce = executor.execute(job("def broken(:\n    pass\n", 1000, 65536), test);
        assertEquals("CE", ce.status());

        var containers = docker.listContainersCmd()
                .withShowAll(true)
                .withLabelFilter(List.of(DockerExecutor.SCOPE_LABEL + "=oj-it"))
                .exec();
        assertTrue(containers.isEmpty(), "judge containers must be cleaned");
    }

    @Test
    void memoryLimitProducesMle() {
        JobData.TestCase test = job("", 1000, 65536).testCases().get(0);
        var result = executor.execute(job("x = bytearray(200 * 1024 * 1024)\n", 1000, 65536), test);
        assertEquals("MLE", result.status());
    }

    @Test
    void outputIsBounded() {
        JobData.TestCase test = job("", 1000, 65536).testCases().get(0);
        var result = executor.execute(job("print('x' * 1000000)\n", 1000, 65536), test);
        assertNotEquals("AC", result.status());
    }

    @Test
    void containerHasNoNetworkAndRunsAsNonRoot() {
        JobData.TestCase test = job("", 1000, 65536).testCases().get(0);
        var result = executor.execute(
                job("import os, socket\nprint(os.getuid())\ntry:\n    socket.create_connection(('1.1.1.1', 80), 1)\n    print('NETWORK')\nexcept Exception:\n    print('DENIED')\n", 1000, 65536),
                test);
        // The expected output is intentionally not "3"; this test only proves
        // the process ran without host network and as the non-root uid.
        assertNotEquals("SYSTEM_ERROR", result.status());
        assertEquals("WA", result.status());
        var output = executor.execute(
                job("import os, socket\nprint(os.getuid())\ntry:\n    socket.create_connection(('1.1.1.1', 80), 1)\n    print('NETWORK')\nexcept Exception:\n    print('DENIED')\n", 1000, 65536),
                new JobData.TestCase(1, "1 2\n", "65534\nDENIED\n", false));
        assertEquals("AC", output.status());
    }
}
