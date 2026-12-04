-- q01 登录查询：按用户名取账号（C 的登录接口使用）
-- 参数：@username
-- 说明：
--   1. 用户名使用 utf8mb4_0900_ai_ci 排序规则，大小写不敏感。
--   2. 返回 password_hash，C 校验通过后不要把它放进响应。
--   3. 应用侧应使用预编译语句 WHERE username = ?，本文件用 @变量 便于手工执行。

SET @username = 'stu_lin';

SELECT id,
       username,
       password_hash,
       display_name,
       role,
       student_no,
       status,
       created_at,
       updated_at
FROM `user`
WHERE username = @username;
