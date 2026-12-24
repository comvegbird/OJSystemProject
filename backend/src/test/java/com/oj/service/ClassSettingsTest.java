package com.oj.service;

import com.oj.dto.TeachingDtos.AssignmentDeadlineRequest;
import com.oj.dto.TeachingDtos.AssignmentProblemScoreRequest;
import com.oj.dto.TeachingDtos.AssignmentUpdateRequest;
import com.oj.dto.TeachingDtos.ClassUpdateRequest;
import com.oj.entity.Assignment;
import com.oj.entity.ClassGroup;
import com.oj.entity.Problem;
import com.oj.mapper.ProblemMapper;
import com.oj.mapper.TeachingMapper;
import org.junit.jupiter.api.Test;
import java.time.LocalDateTime;
import java.time.ZoneOffset;
import java.util.List;
import static org.assertj.core.api.Assertions.*;
import static org.mockito.Mockito.*;

class ClassSettingsTest {
    private final TeachingMapper mapper = mock(TeachingMapper.class);
    private final TeachingService service = new TeachingService(mapper, null, null, null);

    private ClassGroup group() {
        var group = new ClassGroup();
        group.setTeacherId(3L);
        group.setCourseId(9L);
        when(mapper.lockClass(1L)).thenReturn(group);
        return group;
    }

    @Test
    void renameKeepsSettingsAndClearingNoticeIsExplicit() {
        group();
        service.updateClass(1L, new ClassUpdateRequest("一班", " 简介 ", "秋季", "测验", true), 3L, "TEACHER");
        var renamed = service.updateClass(1L, new ClassUpdateRequest("二班", null, null, null, null), 3L, "TEACHER");
        assertThat(renamed.archived()).isTrue();
        assertThat(renamed.announcement()).isEqualTo("测验");
        assertThat(renamed.description()).isEqualTo("简介");
        assertThat(renamed.semester()).isEqualTo("秋季");
        assertThat(renamed.courseId()).isEqualTo(9L);
        var restored = service.updateClass(1L, new ClassUpdateRequest("二班", null, null, "", false), 3L, "TEACHER");
        assertThat(restored.archived()).isFalse();
        assertThat(restored.announcement()).isEmpty();
    }

    @Test
    void archivedRosterIsProtectedEvenForOwner() {
        group().setArchived(true);
        assertThatThrownBy(() -> service.removeStudent(1L, 7L, 3L, "TEACHER")).hasMessageContaining("归档");
        verify(mapper, never()).removeStudent(anyLong(), anyLong());
    }

    @Test
    void otherTeacherCannotPostAnnouncements() {
        group();
        assertThatThrownBy(() -> service.updateClass(1L, new ClassUpdateRequest("二班", null, null, "通知", false),
                8L, "TEACHER")).hasMessageContaining("无权");
        verify(mapper, never()).updateClass(any());
    }

    @Test
    void publishedAssignmentDeadlineCanBeExtendedAndPushesSolutions() {
        group();
        Assignment assignment = new Assignment();
        assignment.setId(5L);
        assignment.setClassId(1L);
        assignment.setStatus("PUBLISHED");
        assignment.setDeadline(LocalDateTime.now(ZoneOffset.UTC).plusHours(2));
        when(mapper.lockAssignment(5L)).thenReturn(assignment);
        when(mapper.listAssignmentProblems(5L)).thenReturn(List.of());

        LocalDateTime next = LocalDateTime.now(ZoneOffset.UTC).plusDays(3);
        var updated = service.updateAssignmentDeadline(5L, new AssignmentDeadlineRequest(next), 3L, "TEACHER");

        assertThat(updated.deadline()).isEqualTo(next);
        verify(mapper).updateAssignment(assignment);
        verify(mapper).pushForwardSolutionAvailability(5L, next);
    }

    @Test
    void pastDeadlineOrClearingDependentDeadlineIsRejected() {
        group();
        Assignment assignment = new Assignment();
        assignment.setId(6L);
        assignment.setClassId(1L);
        assignment.setStatus("PUBLISHED");
        when(mapper.lockAssignment(6L)).thenReturn(assignment);
        when(mapper.countDeadlineDependents(6L)).thenReturn(1L);

        LocalDateTime past = LocalDateTime.now(ZoneOffset.UTC).minusMinutes(5);
        assertThatThrownBy(() -> service.updateAssignmentDeadline(6L, new AssignmentDeadlineRequest(past), 3L, "TEACHER"))
                .extracting("status").isEqualTo(400);
        assertThatThrownBy(() -> service.updateAssignmentDeadline(6L, new AssignmentDeadlineRequest(null), 3L, "TEACHER"))
                .extracting("status").isEqualTo(409);
        verify(mapper, never()).updateAssignment(any());
    }

    @Test
    void publishedAssignmentCanEditProblemsAndScoresWithoutChangingPastDeadline() {
        ProblemMapper problemMapper = mock(ProblemMapper.class);
        TeachingService fullService = new TeachingService(mapper, problemMapper, null, null);
        group();
        LocalDateTime pastDeadline = LocalDateTime.now(ZoneOffset.UTC).minusDays(2);
        Assignment assignment = new Assignment();
        assignment.setId(8L);
        assignment.setClassId(1L);
        assignment.setStatus("PUBLISHED");
        assignment.setDeadline(pastDeadline);
        when(mapper.lockAssignment(8L)).thenReturn(assignment);
        when(mapper.listAssignmentProblems(8L)).thenReturn(List.of());
        Problem p1 = new Problem(); p1.setId(10L); p1.setVisibility("public");
        Problem p2 = new Problem(); p2.setId(11L); p2.setVisibility("public");
        when(problemMapper.findById(10L)).thenReturn(p1);
        when(problemMapper.findById(11L)).thenReturn(p2);

        var req = new AssignmentUpdateRequest(null, "调整后作业", "说明", pastDeadline,
                List.of(10L, 11L),
                List.of(new AssignmentProblemScoreRequest(10L, 40), new AssignmentProblemScoreRequest(11L, 60)));
        fullService.updateAssignment(8L, req, 3L, "TEACHER");

        verify(mapper).removeAssignmentProblems(8L);
        verify(mapper).addAssignmentProblem(8L, 10L, 1, 40);
        verify(mapper).addAssignmentProblem(8L, 11L, 2, 60);
    }
}
