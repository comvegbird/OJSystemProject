-- ============================================================================
-- OJ 在线评测系统 · 开发种子数据（第 1 周）
--
-- 负责人：B（数据库与数据逻辑，王浩渤）
-- 版本：V1（2026-12-01）
-- 用法：先执行 db/migrations/V1__core_schema.sql，再在空库执行本文件。
-- 说明：
--   1. 本文件只用于开发/演示库，账号密码均为开发口令 123456（BCrypt 存储）。
--   2. 使用显式主键，便于 C、D、F 写测试和联调时引用固定编号。
--   3. 提交记录覆盖 WA / AC / TLE / CE 四种状态，供页面展示历史与状态。
--   4. 题目 101~103 已发布，104 为草稿，用于验证“草稿学生不可见”。
-- ============================================================================

SET NAMES utf8mb4;

-- ---------------------------------------------------------------------------
-- 账号（密码统一为 123456，BCrypt cost 10）
-- ---------------------------------------------------------------------------
INSERT INTO `user` (id, username, password_hash, display_name, role, student_no, status) VALUES
(1, 'admin',      '$2b$10$9t7nPCr3Zmat9IhGxWZft.4pMG4vyjghKeAC/vljuofZ7ZCdthEwi', '系统管理员', 'ADMIN',   NULL,         'ACTIVE'),
(2, 'teacher_du', '$2b$10$j4NJ83JghVd.rrCl.KXWLeIsYXL63SASW6IWJ/HbqskX9Wy6.JM9m', '杜文峰',     'TEACHER', NULL,         'ACTIVE'),
(3, 'teacher_li', '$2b$10$GtKJnp.5YicKsnGr/dHivuZ902wYCcR0SM5eE06q1/L6ExKWQ7ZYq', '李老师',     'TEACHER', NULL,         'ACTIVE'),
(4, 'stu_lin',    '$2b$10$H5AKC34A/lIlqk8qTSzeGO4TvAH3QwJvCjehMOvPca2aWc3Q7r5aG', '小林',       'STUDENT', '2023150101', 'ACTIVE'),
(5, 'stu_zhang',  '$2b$10$zYrwnD9.JXGMP2h1UZLxV.7op6N4IqrZd8AhaX/UVZAyfpW2E7MbC', '小张',       'STUDENT', '2023150102', 'ACTIVE'),
(6, 'stu_chen',   '$2b$10$sZ4gWiejsQjkHSGIYg.r4Oidz/g6wmBY1icH35Q3GCYnbxvajytZ6', '小陈',       'STUDENT', '2023150103', 'ACTIVE');

-- ---------------------------------------------------------------------------
-- 知识点标签
-- ---------------------------------------------------------------------------
INSERT INTO tag (id, name) VALUES
(1, '基础语法'),
(2, '数学'),
(3, '字符串'),
(4, '双指针'),
(5, '数组'),
(6, '前缀和');

-- ---------------------------------------------------------------------------
-- 题目
-- ---------------------------------------------------------------------------
INSERT INTO problem
(id, title, statement, input_format, output_format, difficulty, time_limit_ms, memory_limit_mb, is_published, created_by) VALUES
(101, 'A + B 问题',
 '给定两个整数 $a$ 和 $b$，输出它们的和。\n\n这是第 1 周演示用的入门题，用于验证提交、判题与历史记录链路。',
 '一行两个整数 $a$、$b$，用空格分隔。\n\n$-2\\times10^9 \\le a, b \\le 2\\times10^9$。',
 '输出一个整数，表示 $a + b$。',
 'EASY', 1000, 256, 1, 2),
(102, '回文串判断',
 '给定一个只包含小写字母的字符串 $s$，判断它是否为回文串。\n\n回文串：正着读和倒着读相同。',
 '一行一个字符串 $s$，长度不超过 $10^5$。',
 '如果是回文串输出 `YES`，否则输出 `NO`。',
 'EASY', 1000, 128, 1, 2),
(103, '区间求和',
 '给定长度为 $n$ 的整数数组 $a$ 和 $q$ 次询问，每次询问区间 $[l, r]$ 的元素和。\n\n直接每次累加可能超时，请思考前缀和做法。',
 '第一行两个整数 $n$、$q$。\n第二行 $n$ 个整数 $a_i$。\n接下来 $q$ 行，每行两个整数 $l$、$r$（下标从 1 开始）。',
 '对每次询问输出一行一个整数，表示区间和。',
 'MEDIUM', 2000, 256, 1, 3),
(104, '草稿：两数最大值（尚未发布）',
 '给定两个整数，输出较大的那个。\n\n本题用于验证草稿题目不会出现在学生端列表。',
 '一行两个整数 $a$、$b$。',
 '输出较大的整数。',
 'EASY', 1000, 128, 0, 3);

-- ---------------------------------------------------------------------------
-- 题目-标签关系
-- ---------------------------------------------------------------------------
INSERT INTO problem_tag (problem_id, tag_id) VALUES
(101, 1), (101, 2),
(102, 3), (102, 4),
(103, 5), (103, 6),
(104, 1);

-- ---------------------------------------------------------------------------
-- 测试点（case_no 在题目内唯一；is_sample = 1 的才可给学生看）
-- ---------------------------------------------------------------------------
INSERT INTO test_case (problem_id, case_no, input_data, expected_output, is_sample) VALUES
-- 101 A + B
(101, 1, '1 2\n', '3\n', 1),
(101, 2, '-5 8\n', '3\n', 1),
(101, 3, '0 0\n', '0\n', 0),
(101, 4, '2000000000 2000000000\n', '4000000000\n', 0),
(101, 5, '-2000000000 -2000000000\n', '-4000000000\n', 0),
(101, 6, '123456789 987654321\n', '1111111110\n', 0),
-- 102 回文串
(102, 1, 'level\n', 'YES\n', 1),
(102, 2, 'hello\n', 'NO\n', 1),
(102, 3, 'a\n', 'YES\n', 0),
(102, 4, 'abba\n', 'YES\n', 0),
(102, 5, 'abcba\n', 'YES\n', 0),
(102, 6, 'abcd\n', 'NO\n', 0),
-- 103 区间求和
(103, 1, '5 3\n1 2 3 4 5\n1 3\n2 5\n1 5\n', '6\n14\n15\n', 1),
(103, 2, '1 1\n7\n1 1\n', '7\n', 1),
(103, 3, '10 2\n-1 2 -3 4 -5 6 -7 8 -9 10\n1 10\n3 7\n', '5\n-5\n', 0),
(103, 4, '5 1\n1000000000 1000000000 1000000000 1000000000 1000000000\n1 5\n', '5000000000\n', 0),
(103, 5, '6 2\n0 0 0 0 0 0\n1 6\n2 2\n', '0\n0\n', 0),
-- 104 草稿题
(104, 1, '3 5\n', '5\n', 0);

-- ---------------------------------------------------------------------------
-- 提交记录（id 即提交编号；时间按编号递增）
-- 1001 小林 A+B 首次用减法，WA
-- 1002 小林 A+B 改为加法，AC
-- 1003 小张 回文串 AC
-- 1004 小陈 区间求和 暴力超时，TLE
-- 1005 小张 回文串 括号未闭合，CE
-- ---------------------------------------------------------------------------
INSERT INTO submission
(id, user_id, problem_id, language, source_code, status, score, time_used_ms, memory_used_kb, error_message, submitted_at, judged_at) VALUES
(1001, 4, 101, 'PYTHON',
 'a, b = map(int, input().split())\nprint(a - b)\n',
 'WA', 0, 18, 9216, NULL,
 CURRENT_TIMESTAMP(3) - INTERVAL 3 DAY,
 CURRENT_TIMESTAMP(3) - INTERVAL 3 DAY),
(1002, 4, 101, 'PYTHON',
 'a, b = map(int, input().split())\nprint(a + b)\n',
 'AC', 100, 12, 9216, NULL,
 CURRENT_TIMESTAMP(3) - INTERVAL 3 DAY + INTERVAL 2 MINUTE,
 CURRENT_TIMESTAMP(3) - INTERVAL 3 DAY + INTERVAL 2 MINUTE),
(1003, 5, 102, 'PYTHON',
 's = input().strip()\nprint("YES" if s == s[::-1] else "NO")\n',
 'AC', 100, 15, 9216, NULL,
 CURRENT_TIMESTAMP(3) - INTERVAL 2 DAY,
 CURRENT_TIMESTAMP(3) - INTERVAL 2 DAY),
(1004, 6, 103, 'PYTHON',
 'n, q = map(int, input().split())\na = list(map(int, input().split()))\nfor _ in range(q):\n    l, r = map(int, input().split())\n    print(sum(a[l - 1:r]))\n',
 'TLE', 0, 2150, 12288, '运行时间超过 2000 ms 限制',
 CURRENT_TIMESTAMP(3) - INTERVAL 1 DAY,
 CURRENT_TIMESTAMP(3) - INTERVAL 1 DAY),
(1005, 5, 102, 'PYTHON',
 's = input().strip()\nprint("YES" if s == s[::-1] else "NO"\n',
 'CE', 0, NULL, NULL, '第 2 行括号未闭合：SyntaxError: unexpected EOF while parsing',
 CURRENT_TIMESTAMP(3) - INTERVAL 6 HOUR,
 CURRENT_TIMESTAMP(3) - INTERVAL 6 HOUR);
