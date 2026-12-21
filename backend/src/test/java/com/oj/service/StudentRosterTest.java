package com.oj.service;

import com.oj.entity.ClassGroup;
import com.oj.entity.User;
import com.oj.mapper.TeachingMapper;
import com.oj.mapper.UserMapper;
import org.apache.poi.xssf.usermodel.XSSFWorkbook;
import org.junit.jupiter.api.Test;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.mock.web.MockMultipartFile;

import java.io.ByteArrayOutputStream;
import java.io.IOException;

import static org.assertj.core.api.Assertions.*;
import static org.mockito.Mockito.*;

class StudentRosterTest {
    private final TeachingMapper classes = mock(TeachingMapper.class);
    private final UserMapper users = mock(UserMapper.class);
    private final TeachingService service = new TeachingService(classes, null, users, null);

    @Test
    void onlyOwnerCanImport() {
        // 即使文件无效，也应先拒绝其他班级的老师，且不查询学生账号。
        var group = new ClassGroup();
        group.setTeacherId(2L);
        when(classes.lockClass(1L)).thenReturn(group);
        assertThatThrownBy(() -> service.importStudents(1L, null, 3L, "TEACHER"))
                .isInstanceOf(AuthService.ApiException.class).hasMessage("无权管理该班级");
        verifyNoInteractions(users);
    }

    @Test
    void importsValidStudentsAndReportsOriginalRowNumbers() throws IOException {
        var group = new ClassGroup();
        group.setTeacherId(2L);
        when(classes.lockClass(1L)).thenReturn(group);
        when(users.lockUserByUsername("007")).thenReturn(student(7L));
        when(users.lockUserByUsername("old")).thenReturn(student(8L));
        // 区分数据库里已存在的成员和本次表格内的重复记录。
        doThrow(new DuplicateKeyException("existing")).when(classes).addStudent(1L, 8L);
        var result = service.importStudents(1L, roster("用户名"), 2L, "TEACHER");
        assertThat(result.added()).isEqualTo(1);
        assertThat(result.skipped()).isEqualTo(2);
        assertThat(result.failed()).isEqualTo(2);
        assertThat(result.details()).extracting(line -> line.split(" ")[1]).containsExactly("4", "5", "6", "7");
        verify(classes).addStudent(1L, 7L);
        verify(users).lockUserByUsername("007");
    }

    @Test
    void rejectsMissingUsernameColumn() {
        // 姓名可能重名，不能将它当作登录账号。
        assertThatThrownBy(() -> StudentRoster.read(roster("姓名"))).hasMessageContaining("用户名");
    }

    private User student(long id) {
        var user = new User();
        user.setId(id);
        user.setRole("STUDENT");
        user.setStatus("ACTIVE");
        return user;
    }

    private MockMultipartFile roster(String header) throws IOException {
        try (var book = new XSSFWorkbook(); var output = new ByteArrayOutputStream()) {
            var sheet = book.createSheet();
            sheet.createRow(0).createCell(1).setCellValue(header);
            // Excel 将 007 存成数字 7 时，需要按单元格显示格式还原账号。
            var cell = sheet.createRow(1).createCell(1);
            cell.setCellValue(7);
            var style = book.createCellStyle();
            style.setDataFormat(book.createDataFormat().getFormat("000"));
            cell.setCellStyle(style);
            sheet.createRow(3).createCell(1).setCellValue("007");
            sheet.createRow(4).createCell(1).setCellValue("old");
            sheet.createRow(5).createCell(1).setCellValue("unknown");
            sheet.createRow(6).createCell(1).setCellFormula("1+2");
            book.write(output);
            return new MockMultipartFile("file", output.toByteArray());
        }
    }
}
