package com.oj.ai;

import com.fasterxml.jackson.core.JsonParser;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import com.networknt.schema.JsonSchema;
import com.networknt.schema.JsonSchemaFactory;
import com.networknt.schema.SpecVersion;
import org.springframework.core.io.ClassPathResource;
import org.springframework.stereotype.Component;

import java.io.IOException;
import java.util.HashSet;
import java.util.Set;

@Component
public class AiContract {
    static final String VERSION = "1.0";
    private final JsonSchema input = schema("ai-model-input-v1.schema.json");
    private final JsonSchema output = schema("ai-model-output-v1.schema.json");
    private final JsonSchema selections = schema("ai-practice-selections-v1.schema.json");
    private final ObjectMapper json;

    public AiContract(ObjectMapper json) {
        this.json = json;
    }

    boolean validInput(JsonNode node) {
        return input.validate(node).isEmpty();
    }

    ObjectNode validatedReply(String content, AiContext.Prepared context) {
        JsonNode payload;
        try {
            payload = json.reader().with(DeserializationFeature.FAIL_ON_TRAILING_TOKENS)
                    .with(JsonParser.Feature.STRICT_DUPLICATE_DETECTION).readTree(content);
        } catch (JsonProcessingException e) {
            return null;
        }
        if (payload == null || !payload.isObject() || payload.size() != 2 || !payload.has("analysis")
                || !payload.has("recommendations")) return null;
        JsonNode analysis = payload.get("analysis");
        JsonNode recommendations = payload.get("recommendations");
        if (!output.validate(analysis).isEmpty() || !selections.validate(recommendations).isEmpty()) return null;
        for (JsonNode hypothesis : analysis.get("hypotheses")) {
            if (hypothesis.get("summary").asText().isBlank() || hypothesis.get("verification").asText().isBlank()) return null;
            for (JsonNode ref : hypothesis.get("evidenceRefs")) {
                if (!context.evidenceRefs().contains(ref.asText())) return null;
            }
        }
        for (String section : Set.of("knowledgeSummaries", "practiceFocus")) {
            String prose = "knowledgeSummaries".equals(section) ? "summary" : "reason";
            for (JsonNode summary : analysis.get(section)) {
                if (!context.knowledgeLabels().containsKey(summary.get("knowledgeRef").asText())
                        || summary.get(prose).asText().isBlank()) return null;
            }
        }
        var resolved = json.createObjectNode();
        resolved.set("analysis", analysis);
        resolved.set("knowledgeLabels", json.valueToTree(context.knowledgeLabels()));
        var rows = resolved.putArray("recommendations");
        var seen = new HashSet<String>();
        // 模型只能从本次候选列表中选择，真实题号和作业 ID 由服务端根据引用还原。
        for (JsonNode recommendation : recommendations) {
            String ref = recommendation.get("candidateRef").asText();
            var candidate = context.candidates().get(ref);
            String reason = recommendation.get("reason").asText();
            if (candidate == null || !seen.add(ref) || reason.isBlank()) return null;
            var row = rows.addObject().put("problemId", candidate.problemId()).put("reason", reason);
            if (candidate.assignmentId() != null) row.put("assignmentId", candidate.assignmentId());
        }
        return resolved;
    }

    private static JsonSchema schema(String file) {
        try (var stream = new ClassPathResource("contracts/" + file).getInputStream()) {
            return JsonSchemaFactory.getInstance(SpecVersion.VersionFlag.V202012).getSchema(stream);
        } catch (IOException e) {
            throw new IllegalStateException("AI contract resource missing: " + file, e);
        }
    }
}
