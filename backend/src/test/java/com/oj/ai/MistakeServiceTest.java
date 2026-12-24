package com.oj.ai;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.oj.ai.MistakeDtos.Stats;
import com.oj.ai.MistakeDtos.VerdictCount;
import com.oj.mapper.MistakeMapper;
import com.oj.service.AuthService.ApiException;
import org.junit.jupiter.api.Test;

import java.time.LocalDate;
import java.time.ZoneOffset;
import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

/**
 * 错题本统计服务测试：使用 Mock Mapper 校验统计项补齐与统计天数范围校验。
 */
class MistakeServiceTest {
    private final MistakeMapper mistakes = mock(MistakeMapper.class);
    private final MistakeService service = new MistakeService(mistakes, null, null, null, null, null, new ObjectMapper());

    /** 统计结果应补齐缺失判题类型与日期，并正确汇总错题、纠正、提交和知识点数据。 */
    @Test
    void statsFillMissingVerdictsAndDays() {
        // 模拟数据库只返回有记录的日期和错误类型，验证前端图表需要的空位是否补零。
        LocalDate today = LocalDate.now(ZoneOffset.UTC);
        when(mistakes.failureCounts(7L)).thenReturn(List.of(new MistakeMapper.VerdictRow("WA", 3L)));
        when(mistakes.dailyCounts(eq(7L), any())).thenReturn(List.of(new MistakeMapper.DayRow(today.toString(), 2L, 1L)));
        when(mistakes.knowledgeStats(7L)).thenReturn(List.of(new MistakeMapper.KnowledgeRow(4L, "递归", 2L, 1L, 1L, 3L)));
        when(mistakes.mistakeCount(7L, null, null, null, null)).thenReturn(2L);
        when(mistakes.mistakeCount(7L, null, "OPEN", null, null)).thenReturn(1L);
        when(mistakes.mistakeCount(7L, null, "CORRECTED", null, null)).thenReturn(1L);
        when(mistakes.submissionCount(7L)).thenReturn(5L);

        Stats stats = service.stats(7L, 3);

        assertThat(stats.verdicts()).extracting(VerdictCount::status).containsExactly("WA", "TLE", "MLE", "RE", "CE");
        assertThat(stats.verdicts()).extracting(VerdictCount::count).containsExactly(3L, 0L, 0L, 0L, 0L);
        assertThat(stats.timeline()).hasSize(3);
        assertThat(stats.timeline().getFirst().date()).isEqualTo(today.minusDays(2).toString());
        assertThat(stats.timeline().getFirst().accepted()).isZero();
        assertThat(stats.timeline().getLast().date()).isEqualTo(today.toString());
        assertThat(stats.timeline().getLast().accepted()).isEqualTo(2L);
        assertThat(stats.timeline().getLast().failed()).isEqualTo(1L);
        assertThat(stats.totals().mistakes()).isEqualTo(2L);
        assertThat(stats.totals().open()).isEqualTo(1L);
        assertThat(stats.totals().corrected()).isEqualTo(1L);
        assertThat(stats.totals().failures()).isEqualTo(3L);
        assertThat(stats.totals().submissions()).isEqualTo(5L);
        assertThat(stats.totals().knowledgePoints()).isEqualTo(1L);
        assertThat(stats.knowledgePoints().getFirst().open()).isEqualTo(1L);
        assertThat(stats.knowledgePoints().getFirst().corrected()).isEqualTo(1L);
    }

    /** 统计天数超出支持范围（0 或 366）时应抛出业务异常且不访问 Mapper。 */
    @Test
    void statsRejectDaysOutsideTheSupportedRange() {
        // 非法统计范围应在查询数据库前被拦截，避免无效的历史扫描。
        assertThatThrownBy(() -> service.stats(7L, 0)).isInstanceOf(ApiException.class);
        assertThatThrownBy(() -> service.stats(7L, 366)).isInstanceOf(ApiException.class);
        verifyNoInteractions(mistakes);
    }

    /** 每个学生拥有独立的错题本 AI 配额作用域，默认上限为 5 次。 */
    @Test
    void studentAiBudgetIsScopedPerStudentWithDefaultFiveCalls() {
        var props = new AiProperties(true, "mock", "http://localhost", "demo", null, 10, 1024, 0, 0, 10);
        assertThat(props.studentQuota()).isEqualTo(5);
        assertThat(props.studentScope(42L)).isEqualTo("mock:u:42");
        assertThat(props.studentScope(43L)).isEqualTo("mock:u:43");
    }
}
