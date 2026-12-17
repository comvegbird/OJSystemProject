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
 * Real Docker checks for the multi-language judge sandbox. Disabled by default:
 *
 *   RUN_DOCKER_IT=true ./mvnw test -Dtest=DockerExecutorIT
 */
@EnabledIfEnvironmentVariable(named = "RUN_DOCKER_IT", matches = "true")
class DockerExecutorIT {
    private static final String IMAGE = System.getenv().getOrDefault("JUDGE_IMAGE", "oj-judge-runtime:1.0");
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

    private JobData job(String language, String code, int timeLimitMs, int memoryLimitKb) {
        return new JobData(1L, 1L, 1L, "A+B", language, code, timeLimitMs, memoryLimitKb,
                List.of(new JobData.TestCase(1, "1 2\n", "3\n", false)));
    }

    private JobData.TestCase sampleCase() {
        return new JobData.TestCase(1, "1 2\n", "3\n", false);
    }

    @Test
    void pythonStatusesAndCleanup() {
        var test = sampleCase();
        var ac = executor.execute(job("python", "a, b = map(int, input().split())\nprint(a + b)\n", 1000, 65536), test);
        assertEquals("AC", ac.status());
        assertNotNull(ac.timeUsedMs());
        assertTrue(ac.timeUsedMs() < 1000, "Python student runtime must be under 1s");

        assertEquals("WA", executor.execute(job("python", "print(0)\n", 1000, 65536), test).status());
        assertEquals("TLE", executor.execute(job("python", "while True:\n    pass\n", 100, 65536), test).status());
        assertEquals("RE", executor.execute(job("python", "raise RuntimeError('boom')\n", 1000, 65536), test).status());
        assertEquals("CE", executor.execute(job("python", "def broken(:\n    pass\n", 1000, 65536), test).status());
        assertEquals("MLE", executor.execute(job("python", "x = bytearray(200 * 1024 * 1024)\n", 1000, 65536), test).status());
        assertEquals("RE", executor.execute(job("python", "print('x' * 1000000)\n", 1000, 65536), test).status());
        assertCleanContainers();
    }

    @Test
    void cStatuses() {
        var test = sampleCase();
        String ac = "#include <stdio.h>\nint main(){ long long a,b; scanf(\"%lld%lld\",&a,&b); printf(\"%lld\\n\",a+b); return 0; }\n";
        assertEquals("AC", executor.execute(job("c", ac, 1000, 65536), test).status());
        assertEquals("WA", executor.execute(job("c", "#include <stdio.h>\nint main(){ printf(\"0\\n\"); return 0; }\n", 1000, 65536), test).status());
        assertEquals("CE", executor.execute(job("c", "int main( { return 0; }\n", 1000, 65536), test).status());
        assertEquals("TLE", executor.execute(job("c", "int main(){ while(1){} return 0; }\n", 100, 65536), test).status());
        assertCleanContainers();
    }

    @Test
    void cppStatusesAndAliases() {
        var test = sampleCase();
        String ac = "#include <bits/stdc++.h>\nusing namespace std;\nint main(){ long long a,b; cin>>a>>b; cout<<a+b<<'\\n'; return 0; }\n";
        assertEquals("AC", executor.execute(job("cpp", ac, 1000, 65536), test).status());
        assertEquals("AC", executor.execute(job("C++", ac, 1000, 65536), test).status());
        assertEquals("WA", executor.execute(job("cpp", "#include <iostream>\nint main(){ std::cout<<0<<'\\n'; }\n", 1000, 65536), test).status());
        assertEquals("CE", executor.execute(job("cpp", "int main( { return 0; }\n", 1000, 65536), test).status());
        assertCleanContainers();
    }

    @Test
    void javaStatuses() {
        var test = sampleCase();
        String ac = "import java.util.*;\npublic class Main { public static void main(String[] args){ Scanner sc=new Scanner(System.in); long a=sc.nextLong(), b=sc.nextLong(); System.out.println(a+b); } }\n";
        assertEquals("AC", executor.execute(job("java", ac, 1000, 65536), test).status());
        assertEquals("WA", executor.execute(job("java", "public class Main { public static void main(String[] args){ System.out.println(0); } }\n", 1000, 65536), test).status());
        assertEquals("CE", executor.execute(job("java", "public class Main { public static void main(String[] args { } }\n", 1000, 65536), test).status());
        var mle = executor.execute(job("java", "public class Main { public static void main(String[] args){ byte[] data = new byte[200 * 1024 * 1024]; System.out.println(data.length); } }\n", 1000, 65536), test);
        assertEquals("MLE", mle.status());
        assertCleanContainers();
    }

    @Test
    void nonRootWithoutNetworkAndOutputBounded() {
        var test = new JobData.TestCase(1, "1 2\n", "65534\nDENIED\n", false);
        String code = "import os, socket\nprint(os.getuid())\ntry:\n    socket.create_connection(('1.1.1.1', 80), 1)\n    print('NETWORK')\nexcept Exception:\n    print('DENIED')\n";
        assertEquals("AC", executor.execute(job("python", code, 1000, 65536), test).status());
        assertCleanContainers();
    }

    private void assertCleanContainers() {
        var containers = docker.listContainersCmd()
                .withShowAll(true)
                .withLabelFilter(List.of(DockerExecutor.SCOPE_LABEL + "=oj-it"))
                .exec();
        assertTrue(containers.isEmpty(), "judge containers must be cleaned");
    }
}
