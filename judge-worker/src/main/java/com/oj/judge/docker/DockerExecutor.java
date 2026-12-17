package com.oj.judge.docker;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.github.dockerjava.api.DockerClient;
import com.github.dockerjava.api.async.ResultCallback;
import com.github.dockerjava.api.command.CreateContainerResponse;
import com.github.dockerjava.api.command.InspectContainerResponse;
import com.github.dockerjava.api.command.WaitContainerResultCallback;
import com.github.dockerjava.api.exception.NotFoundException;
import com.github.dockerjava.api.model.Capability;
import com.github.dockerjava.api.model.Frame;
import com.github.dockerjava.api.model.HostConfig;
import com.github.dockerjava.api.model.LogConfig;
import com.github.dockerjava.api.model.Mount;
import com.github.dockerjava.api.model.MountType;
import com.github.dockerjava.api.model.StreamType;
import com.oj.judge.dto.JobData;
import org.apache.commons.compress.archivers.tar.TarArchiveEntry;
import org.apache.commons.compress.archivers.tar.TarArchiveOutputStream;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.regex.Pattern;
import java.util.concurrent.TimeUnit;

@Component
public class DockerExecutor {
    public static final String SCOPE_LABEL = "oj.judge.scope";
    public static final String EXPIRATION_LABEL = "oj.judge.expires";
    private static final Logger log = LoggerFactory.getLogger(DockerExecutor.class);
    private static final String WORK_DIR = "/work";

    private final DockerClient docker;
    private final ObjectMapper objectMapper;
    private final String image;
    private final String sandboxScope;
    private final String sandboxScript;
    private static final Pattern JAVA_PUBLIC_CLASS = Pattern.compile(
            "\\bpublic\\s+(?:(?:final|abstract|strictfp)\\s+)*class\\s+([A-Za-z_$][A-Za-z0-9_$]*)");

    public DockerExecutor(DockerClient docker,
                          ObjectMapper objectMapper,
                          @Value("${app.judge-image}") String image,
                          @Value("${app.sandbox-scope:oj}") String sandboxScope) {
        this.docker = docker;
        this.objectMapper = objectMapper;
        this.image = image;
        this.sandboxScope = sandboxScope;
        try (var stream = getClass().getResourceAsStream("/sandbox.py")) {
            if (stream == null) throw new IllegalStateException("Missing /sandbox.py resource");
            this.sandboxScript = new String(stream.readAllBytes(), StandardCharsets.UTF_8);
        } catch (java.io.IOException e) {
            throw new IllegalStateException("Cannot load /sandbox.py resource", e);
        }
    }

    public CaseResult execute(JobData job, JobData.TestCase testCase) {
        String language = normalizeLanguage(job.language());
        if (language == null) throw new IllegalStateException("Unsupported judge language: " + job.language());
        int timeLimitMs = Math.max(1, job.timeLimitMs() == null ? 2000 : job.timeLimitMs());
        long memoryLimitKb = Math.max(1024L, job.memoryLimitKb() == null ? 65536L : job.memoryLimitKb());
        double seconds = timeLimitMs / 1000.0;
        long memoryBytes = memoryLimitKb * 1024L;
        long containerMemory = containerMemory(language, memoryBytes);
        long expiration = System.currentTimeMillis() / 1000L + (long) seconds + 120L;
        String containerId = null;
        try {
            ensureImage();
            HostConfig hostConfig = HostConfig.newHostConfig()
                    .withNetworkMode("none")
                    .withMemory(containerMemory)
                    .withMemorySwap(containerMemory)
                    .withNanoCPUs(1_000_000_000L)
                    .withPidsLimit(32L)
                    .withCapDrop(Capability.ALL)
                    .withSecurityOpts(List.of("no-new-privileges"))
                    .withReadonlyRootfs(true)
                    .withTmpFs(Map.of(
                            "/tmp", "rw,noexec,nosuid,nodev,size=16m",
                            "/run/judge", "rw,exec,nosuid,nodev,size=32m,mode=1777"))
                    .withMounts(List.of(new Mount().withType(MountType.VOLUME).withTarget(WORK_DIR)))
                    .withLogConfig(new LogConfig(LogConfig.LoggingType.JSON_FILE,
                            Map.of("max-size", "1m", "max-file", "1")));

            CreateContainerResponse created = docker.createContainerCmd(image)
                    .withCmd("python", "-I", "-B", "-c", sandboxScript,
                            language, Double.toString(seconds), Long.toString(memoryBytes))
                    .withUser("65534:65534")
                    .withWorkingDir(WORK_DIR)
                    .withLabels(Map.of(SCOPE_LABEL, sandboxScope,
                            EXPIRATION_LABEL, Long.toString(expiration)))
                    .withHostConfig(hostConfig)
                    .exec();
            containerId = created.getId();
            String code = job.code() == null ? "" : job.code();
            copyCase(containerId, sourceFileName(language, code), code,
                    testCase.input() == null ? "" : testCase.input());
            docker.startContainerCmd(containerId).exec();

            WaitContainerResultCallback waitCallback = new WaitContainerResultCallback();
            docker.waitContainerCmd(containerId).exec(waitCallback);
            Integer exitCode = waitCallback.awaitStatusCode((long) seconds + 25, TimeUnit.SECONDS);
            if (exitCode == null) {
                try {
                    docker.killContainerCmd(containerId).exec();
                } catch (Exception ignored) {
                }
                throw new IllegalStateException("Sandbox wait timed out");
            }

            InspectContainerResponse inspected = docker.inspectContainerCmd(containerId).exec();
            if (Boolean.TRUE.equals(inspected.getState().getOOMKilled())) {
                return new CaseResult("MLE", null, null);
            }
            if (exitCode != 0) {
                throw new IllegalStateException("Sandbox runner exited with status " + exitCode);
            }

            String logs = readLogs(containerId);
            JsonNode report = objectMapper.readTree(logs);
            if (report == null || !report.isObject() || !report.hasNonNull("status")) {
                throw new IllegalStateException("Sandbox runner returned an invalid report");
            }
            String status = report.get("status").asText();
            Integer timeMs = numberAsInt(report.get("timeMs"));
            Integer memoryKb = numberAsInt(report.get("memoryKb"));
            if ("OK".equals(status)) {
                String output = report.path("output").asText("");
                String expected = testCase.expectedOutput() == null ? "" : testCase.expectedOutput();
                status = output.strip().equals(expected.strip()) ? "AC" : "WA";
            }
            return new CaseResult(status, timeMs, memoryKb);
        } catch (RuntimeException e) {
            throw e;
        } catch (Exception e) {
            throw new IllegalStateException("Sandbox execution failed: " + e.getMessage(), e);
        } finally {
            if (containerId != null) {
                try {
                    docker.removeContainerCmd(containerId).withForce(true).withRemoveVolumes(true).exec();
                } catch (NotFoundException ignored) {
                } catch (Exception e) {
                    log.warn("Could not remove judge container {}: {}", containerId, e.getMessage());
                }
            }
        }
    }

    private void ensureImage() {
        try {
            docker.inspectImageCmd(image).exec();
        } catch (NotFoundException missing) {
            String[] parts = splitImage(image);
            try {
                docker.pullImageCmd(parts[0]).withTag(parts[1]).start().awaitCompletion();
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                throw new IllegalStateException("Interrupted while pulling judge image " + image, e);
            }
        }
    }

    private static String[] splitImage(String image) {
        int slash = image.lastIndexOf('/');
        int colon = image.lastIndexOf(':');
        if (colon > slash) {
            return new String[]{image.substring(0, colon), image.substring(colon + 1)};
        }
        return new String[]{image, "latest"};
    }

    public static String normalizeLanguage(String raw) {
        if (raw == null) return null;
        return switch (raw.strip().toLowerCase(Locale.ROOT)) {
            case "python", "python3", "py" -> "python";
            case "c", "gcc" -> "c";
            case "cpp", "c++", "cxx", "g++" -> "cpp";
            case "java" -> "java";
            default -> null;
        };
    }

    private static long containerMemory(String language, long memoryBytes) {
        return switch (language) {
            case "c", "cpp" -> Math.max(memoryBytes * 2, 256L * 1024 * 1024);
            case "java" -> Math.max(memoryBytes * 2, 384L * 1024 * 1024);
            default -> memoryBytes;
        };
    }

    private static String sourceFileName(String language, String code) {
        return switch (language) {
            case "python" -> "main.py";
            case "c" -> "main.c";
            case "cpp" -> "main.cpp";
            case "java" -> {
                var matcher = JAVA_PUBLIC_CLASS.matcher(code);
                yield (matcher.find() ? matcher.group(1) : "Main") + ".java";
            }
            default -> "main.txt";
        };
    }

    private void copyCase(String containerId, String sourceName, String code, String input) throws Exception {
        ByteArrayOutputStream bytes = new ByteArrayOutputStream();
        try (TarArchiveOutputStream tar = new TarArchiveOutputStream(bytes)) {
            tar.setLongFileMode(TarArchiveOutputStream.LONGFILE_POSIX);
            writeEntry(tar, sourceName, code);
            writeEntry(tar, "input.txt", input);
        }
        try (ByteArrayInputStream inputStream = new ByteArrayInputStream(bytes.toByteArray())) {
            docker.copyArchiveToContainerCmd(containerId)
                    .withRemotePath(WORK_DIR)
                    .withTarInputStream(inputStream)
                    .exec();
        }
    }

    private static void writeEntry(TarArchiveOutputStream tar, String name, String content) throws Exception {
        byte[] data = content.getBytes(StandardCharsets.UTF_8);
        TarArchiveEntry entry = new TarArchiveEntry(name);
        entry.setSize(data.length);
        entry.setMode(0b100100100); // 0444
        tar.putArchiveEntry(entry);
        tar.write(data);
        tar.closeArchiveEntry();
    }

    private String readLogs(String containerId) throws Exception {
        StringBuilder output = new StringBuilder();
        ResultCallback.Adapter<Frame> callback = new ResultCallback.Adapter<>() {
            @Override
            public void onNext(Frame frame) {
                if (frame.getStreamType() == StreamType.STDOUT && frame.getPayload() != null) {
                    output.append(new String(frame.getPayload(), StandardCharsets.UTF_8));
                }
            }
        };
        docker.logContainerCmd(containerId)
                .withStdOut(true)
                .withStdErr(false)
                .withFollowStream(false)
                .exec(callback);
        try {
            if (!callback.awaitCompletion(10, TimeUnit.SECONDS)) {
                throw new IllegalStateException("Timed out reading sandbox logs");
            }
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException("Interrupted while reading sandbox logs", e);
        }
        return output.toString();
    }

    private static Integer numberAsInt(JsonNode node) {
        if (node == null || node.isNull() || !node.isNumber()) return null;
        return (int) node.asDouble();
    }

    public record CaseResult(String status, Integer timeUsedMs, Integer memoryKb) {
    }
}
