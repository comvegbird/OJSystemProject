package com.oj.ai;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ArrayNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import com.oj.ai.MistakeDtos.Candidate;
import com.oj.entity.Problem;
import com.oj.entity.Submission;
import com.oj.mapper.MistakeMapper;
import com.oj.mapper.TestCaseMapper;
import com.oj.mongodb.DiagnosticsService;
import com.oj.service.AuthService.ApiException;
import org.springframework.core.env.Environment;
import org.springframework.stereotype.Component;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.regex.Pattern;

@Component
public class AiContext {
    static final Set<String> FAILURES = Set.of("WA", "TLE", "MLE", "RE", "CE");
    private static final Pattern PRIVATE_TEXT = Pattern.compile(
            "(?i)\\b[\\w.+-]+@[\\w.-]+\\.[a-z]{2,}\\b"
                    + "|(?<!\\d)1[3-9]\\d{2}(?!0000000)\\d{7}(?!\\d)"
                    + "|(?<!\\d)[1-9]\\d{5}(?:19|20)\\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\\d|3[01])\\d{3}[0-9Xx](?!\\d)"
                    + "|-----BEGIN [A-Z ]*PRIVATE KEY-----"
                    + "|\\b(?:sk-|ghp_|github_pat_|AKIA)[a-z0-9_-]{12,}"
                    + "|\\b(?:api[_-]?key|password|secret|token)\\s*[:=]\\s*[\"'][^\"'\\r\\n]{6,}");
    private final ObjectMapper json;
    private final MistakeMapper mistakes;
    private final TestCaseMapper samples;
    private final DiagnosticsService diagnostics;
    private final AiContract contract;
    private final List<String> localSecrets;
    private final String configHash;

    public AiContext(ObjectMapper json, MistakeMapper mistakes, TestCaseMapper samples, DiagnosticsService diagnostics,
                     AiContract contract, AiProperties settings, Environment environment) {
        this.json = json;
        this.mistakes = mistakes;
        this.samples = samples;
        this.diagnostics = diagnostics;
        this.contract = contract;
        var secrets = new ArrayList<String>();
        if (settings.apiKey() != null && !settings.apiKey().isBlank()) secrets.add(settings.apiKey());
        for (String key : List.of("spring.datasource.password", "spring.rabbitmq.password",
                "spring.data.redis.password", "app.jwt-secret", "app.judge-token", "OJ_MYSQL_ROOT_PASSWORD")) {
            String value = environment.getProperty(key, "");
            if (!value.isBlank()) secrets.add(value);
        }
        localSecrets = List.copyOf(secrets);
        configHash = hash("mistakes-1\n" + settings.provider() + "\n" + settings.baseUrl() + "\n"
                + settings.model() + "\n" + settings.maxTokens() + "\n" + settings.temperature() + "\n" + ModelClient.PROMPT);
    }

    record Prepared(String input, String hash, Map<String, String> knowledgeLabels, Set<String> evidenceRefs,
                    Map<String, Candidate> candidates) {}

    String configHash() {
        return configHash;
    }

    Prepared prepare(Submission attempt, Problem source) {
        long userId = attempt.getUserId();
        long problemId = source.getId();
        var envelope = json.createObjectNode();
        var input = envelope.putObject("analysisInput");
        var problem = input.putObject("problem").put("statement", safeClip(source.getStatement(), 1600));
        var publicSamples = problem.putArray("publicSamples");
        var sampleIds = new HashSet<Integer>();
        var evidenceRefs = new HashSet<>(Set.of("attempt", "problem"));
        for (var sample : samples.findPublicForAnalysis(problemId)) {
            sampleIds.add(sample.getCaseNo());
            evidenceRefs.add("sample-" + sample.getCaseNo());
            publicSamples.addObject().put("caseNo", sample.getCaseNo())
                    .put("input", safeClip(sample.getInputData(), 120)).put("output", safeClip(sample.getExpectedOutput(), 120));
        }
        var knowledgeRows = mistakes.knowledge(problemId).stream().limit(8).toList();
        var aliases = new LinkedHashMap<Long, String>();
        var knowledgeLabels = new LinkedHashMap<String, String>();
        var knowledge = problem.putArray("knowledgePoints");
        for (var row : knowledgeRows) {
            String ref = "kp-" + (aliases.size() + 1);
            aliases.put(row.id(), ref);
            String title = safeClip(row.title(), 72);
            knowledgeLabels.put(ref, title);
            knowledge.addObject().put("ref", ref).put("title", title);
        }
        var attemptNode = input.putObject("attempt").put("language", attempt.getLanguage())
                .put("code", safeClip(attempt.getCode(), 2400)).put("verdict", attempt.getStatus());
        addPublicFeedback(attemptNode.putArray("visibleFeedback"), attempt, sampleIds);

        var history = input.putArray("history");
        var timeline = mistakes.timeline(userId, problemId, 10, 0);
        for (int i = timeline.size() - 1; i >= 0; i--) {
            history.addObject().put("order", timeline.size() - i).put("verdict", timeline.get(i).status());
        }
        var correction = mistakes.correction(userId, problemId, attempt.getCreatedAt(), attempt.getId());
        if (correction != null) {
            envelope.putObject("correction").put("verdict", "AC").put("code", safeClip(correction.getCode(), 1200));
        }
        var candidates = new LinkedHashMap<String, Candidate>();
        var candidateRows = envelope.putArray("practiceCandidates");
        for (var candidate : mistakes.candidates(userId, problemId, source.getDifficulty())) {
            List<String> related = mistakes.knowledge(candidate.problemId()).stream()
                    .map(row -> aliases.get(row.id())).filter(java.util.Objects::nonNull).toList();
            if (!related.isEmpty()) {
                String ref = "candidate-" + (candidates.size() + 1);
                candidates.put(ref, candidate);
                var node = candidateRows.addObject().put("ref", ref).put("title", safeClip(candidate.title(), 72))
                        .put("difficulty", candidate.difficulty());
                node.set("knowledgeRefs", json.valueToTree(related));
            }
        }

        String payload = envelope.toString();
        if (!contract.validInput(input) || ModelClient.byteLength(payload) + ModelClient.byteLength(ModelClient.PROMPT)
                > ModelClient.MAX_MESSAGE_BYTES) {
            throw new ApiException(422, "当前提交的分析资料超出支持范围");
        }
        var candidateKeys = candidates.values().stream().map(c -> c.problemId() + "/" + c.assignmentId()).toList();
        return new Prepared(payload, hash(configHash + "\n" + payload + "\n" + candidateKeys),
                Map.copyOf(knowledgeLabels), Set.copyOf(evidenceRefs), Map.copyOf(candidates));
    }

    private void addPublicFeedback(ArrayNode feedback, Submission submission, Set<Integer> publicIds) {
        var report = diagnostics.findBySubmissionId(submission.getId());
        if (report == null || !submission.getStatus().equals(report.getJudgeResult()) || report.getTestCases() == null) return;
        var seen = new HashSet<Integer>();
        for (var check : report.getTestCases()) {
            if (Boolean.FALSE.equals(check.get("hidden")) && check.get("caseId") instanceof Number id
                    && publicIds.contains(id.intValue()) && check.get("status") instanceof String status
                    && ("AC".equals(status) || FAILURES.contains(status)) && seen.add(id.intValue())) {
                var row = feedback.addObject().put("caseId", id.intValue()).put("status", status);
                if (check.get("executionTimeMs") instanceof Number elapsed && elapsed.intValue() >= 0) {
                    row.put("executionTimeMs", elapsed.intValue());
                }
            }
        }
    }

    boolean containsPrivateText(String value) {
        return value != null && PRIVATE_TEXT.matcher(value).find();
    }

    boolean containsLocalSecret(String value) {
        return value != null && localSecrets.stream().anyMatch(value::contains);
    }

    private String safeClip(String value, int maxBytes) {
        if (containsPrivateText(value)) throw new ApiException(422, "分析资料含疑似敏感信息，请核对后再试");
        int end = 0;
        int bytes = 0;
        while (end < value.length()) {
            int codePoint = value.codePointAt(end);
            bytes += codePoint <= 0x7f ? 1 : codePoint <= 0x7ff ? 2 : codePoint <= 0xffff ? 3 : 4;
            if (bytes > maxBytes) break;
            end += Character.charCount(codePoint);
        }
        if (end == value.length()) return value;
        return value.substring(0, end) + "\n[内容已截断]";
    }

    private static String hash(String value) {
        try {
            return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(value.getBytes(StandardCharsets.UTF_8)));
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
    }
}
