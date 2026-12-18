package com.oj.ai;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.oj.ai.MistakeDtos.Candidate;
import org.junit.jupiter.api.Test;

import java.util.Map;
import java.util.Set;

import static org.junit.jupiter.api.Assertions.*;

/**
 * AI 错题分析契约测试：校验输出结构校验、服务端引用解析与输入 schema 约束。
 */
class AiContractTest {
    private final AiContract contract = new AiContract(new ObjectMapper());
    private final AiContext.Prepared context = new AiContext.Prepared("", "", Map.of("kp-1", "Indexing"),
            Set.of("attempt", "problem", "sample-1"), Map.of("candidate-1", new Candidate(24L, "Related", 1, 12L)));
    private static final String VALID = """
            {
              "analysis": {
                "schemaVersion": "1.0",
                "hypotheses": [{"summary":"Possible off by one","evidenceRefs":["sample-1"],"verification":"Test a singleton"}],
                "knowledgeSummaries": [{"knowledgeRef":"kp-1","summary":"Review indexing"}],
                "practiceFocus": [{"knowledgeRef":"kp-1","reason":"Try the lower boundary"}]
              },
              "recommendations": [{"candidateRef":"candidate-1","reason":"Same boundary"}]
            }
            """;

    /** 合法发布格式应通过校验，且候选题仅根据服务端上下文解析出题目与作业 ID。 */
    @Test
    void acceptsPublishedShapeAndResolvesOnlyServerSideCandidate() {
        var result = contract.validatedReply(VALID, context);
        assertNotNull(result);
        assertEquals("1.0", result.path("analysis").path("schemaVersion").asText());
        assertEquals("Indexing", result.path("knowledgeLabels").path("kp-1").asText());
        assertEquals(24, result.path("recommendations").get(0).path("problemId").asInt());
        assertEquals(12, result.path("recommendations").get(0).path("assignmentId").asInt());
    }

    /** 非法字段、未知或重复引用、尾随内容以及 null 结构都应被拒绝。 */
    @Test
    void rejectsInvalidShapeAndUnknownOrDuplicateReferences() {
        assertNull(contract.validatedReply(VALID.replace("schemaVersion", "unknownField"), context));
        assertNull(contract.validatedReply(VALID.replace("sample-1", "sample-2"), context));
        assertNull(contract.validatedReply(VALID.replace("kp-1", "kp-2"), context));
        assertNull(contract.validatedReply(VALID.replace("candidate-1", "candidate-2"), context));
        assertNull(contract.validatedReply(VALID.replace("Same boundary\"}", "Same boundary\"},"
                + "{\"candidateRef\":\"candidate-1\",\"reason\":\"Duplicate\"}"), context));
        assertNull(contract.validatedReply(VALID + "{}", context));
        assertNull(contract.validatedReply(VALID.replace("\"analysis\":", "\"analysis\":null,\"analysis\":"), context));
    }

    /** 输入 schema 接受合法请求，但拒绝客户端携带提交 ID 或非法判题结果。 */
    @Test
    void existingInputSchemaRejectsIdsAndInvalidVerdicts() throws Exception {
        var json = new ObjectMapper();
        var input = (com.fasterxml.jackson.databind.node.ObjectNode) json.readTree("""
                {"problem":{"statement":"x","publicSamples":[],"knowledgePoints":[]},
                 "attempt":{"language":"python","code":"print(0)","verdict":"WA","visibleFeedback":null},
                 "history":[{"order":1,"verdict":"WA"}]}
                """);
        assertTrue(contract.validInput(input));
        input.put("submissionId", 99);
        assertFalse(contract.validInput(input));
        input.remove("submissionId");
        ((com.fasterxml.jackson.databind.node.ObjectNode) input.get("attempt")).put("verdict", "SYSTEM_ERROR");
        assertFalse(contract.validInput(input));
    }
}
