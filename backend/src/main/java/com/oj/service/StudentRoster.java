package com.oj.service;

import com.oj.service.AuthService.ApiException;
import org.apache.poi.ss.usermodel.*;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

final class StudentRoster {
    record Entry(int number, String username) {}

    static List<Entry> read(MultipartFile file) {
        if (file.isEmpty() || file.getSize() > 1024 * 1024) {
            throw new ApiException(400, "请选择不超过 1 MB 的非空 Excel 文件");
        }
        try (var input = file.getInputStream(); var book = WorkbookFactory.create(input)) {
            var sheet = book.getSheetAt(0);
            var formatter = new DataFormatter(Locale.ROOT);
            int column = -1;
            if (sheet.getRow(0) != null) {
                for (Cell cell : sheet.getRow(0)) {
                    String title = formatter.formatCellValue(cell).strip();
                    if ("用户名".equals(title) || "学生用户名".equals(title) || "username".equalsIgnoreCase(title)) {
                        if (column >= 0) throw new ApiException(400, "用户名列重复");
                        column = cell.getColumnIndex();
                    }
                }
            }
            if (column < 0) throw new ApiException(400, "请在首张工作表第一行填写列名“用户名”");
            var rows = new ArrayList<Entry>();
            for (Row row : sheet) {
                if (row.getRowNum() == 0) continue;
                Cell cell = row.getCell(column);
                if (cell == null || cell.getCellType() == CellType.BLANK) {
                    boolean blank = true;
                    for (Cell other : row) {
                        if (other.getCellType() != CellType.BLANK) {
                            blank = false;
                            break;
                        }
                    }
                    if (blank) continue;
                }
                // 保留 Excel 自定义数字格式中的前导零，禁止执行表格公式。
                String name = cell == null ? "" : switch (cell.getCellType()) {
                    case STRING, NUMERIC -> formatter.formatCellValue(cell).strip();
                    default -> "";
                };
                rows.add(new Entry(row.getRowNum() + 1, name));
                if (rows.size() > 500) throw new ApiException(400, "每次最多导入 500 行");
            }
            if (rows.isEmpty()) throw new ApiException(400, "表格中没有学生数据");
            return rows;
        } catch (ApiException e) {
            throw e;
        } catch (IOException | RuntimeException e) {
            throw new ApiException(400, "无法读取工作表，请上传未加密的 .xlsx 或 .xls 文件");
        }
    }
}
