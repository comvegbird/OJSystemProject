package com.oj.service;

import com.oj.dto.TeachingDtos.ClassUpdateRequest;
import com.oj.entity.ClassGroup;
import com.oj.mapper.TeachingMapper;
import org.junit.jupiter.api.Test;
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
}
