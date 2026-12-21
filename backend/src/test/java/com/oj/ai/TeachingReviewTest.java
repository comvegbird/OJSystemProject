package com.oj.ai;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;

class TeachingReviewTest {
    private final AiProperties settings = new AiProperties(true, "mock", "http://localhost", "demo",
            null, 10, 1024, 0, 0, 10);
    private final TeachingReview review = new TeachingReview(null, null, null,
            new ObjectMapper(), settings, null, null);

    @Test
    void stableInputAlsoRecognizesOldFieldOrders() {
        var request = review.prepare("求和", "A+B", List.of());
        assertThat(request.input()).isEqualTo("""
                {"statement":"求和","title":"A+B","results":[]}""");
        assertThat(request.compatibleFingerprints()).hasSize(6).contains(request.fingerprint());
        assertThat(review.prepare("求和", "A+B", List.of())).isEqualTo(request);
    }

    @Test
    void changedStatisticsOrQuestionMustNotReuseOldReview() {
        // 只兼容字段顺序变化，防止新提交或修改题面后错误复用旧讲评。
        var original = review.prepare("求和", "A+B", List.of());
        var moreAttempts = review.prepare("求和", "A+B", List.of(Map.of("status", "WA", "attempts", 1)));
        var edited = review.prepare("求差", "A+B", List.of());
        assertThat(original.compatibleFingerprints()).doesNotContainAnyElementsOf(moreAttempts.compatibleFingerprints());
        assertThat(original.compatibleFingerprints()).doesNotContainAnyElementsOf(edited.compatibleFingerprints());
    }
}
