#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OJ 在线评测系统 · 第 1 周数据测试

做什么：
  1. 重建测试库 oj_test（DROP + CREATE），执行 V1 迁移和开发种子数据；
  2. 用真实 MySQL 跑唯一约束、外键、CHECK、可见性、提交状态机等用例；
  3. 输出通过/失败明细，可生成 Markdown 报告。

依赖：MySQL 8.0.16+ 的 mysql CLI（不需要 Python 驱动）。
默认连接本仓库配套的便携版：%USERPROFILE%\\.oj-mysql\\mysql-8.0.29-winx64\\bin\\mysql.exe
端口 3307，root 空密码；可用参数覆盖。

示例：
  python db/tests/run_data_tests.py --report docs/05-数据测试报告.md
"""

import argparse
import datetime as dt
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MIGRATION = ROOT / "db" / "migrations" / "V1__core_schema.sql"
SEED = ROOT / "db" / "seed" / "seed_dev.sql"
QUERIES = ROOT / "db" / "queries"
SCHEMA = "oj_test"

TESTS = []


def test(case_id, title, focus):
    """登记一个测试用例。"""

    def decorator(fn):
        TESTS.append({"id": case_id, "title": title, "focus": focus, "fn": fn})
        return fn

    return decorator


class Result:
    def __init__(self, cmd, code, stdout, stderr):
        self.cmd = cmd
        self.code = code
        self.stdout = stdout
        self.stderr = stderr

    @property
    def ok(self):
        return self.code == 0


class Db:
    def __init__(self, exe, host, port, user, password):
        self.exe = str(exe)
        self.host = host
        self.port = str(port)
        self.user = user
        self.password = password

    def _cmd(self, db=None, skip_names=True, force=False):
        cmd = [
            self.exe,
            f"--host={self.host}",
            f"--port={self.port}",
            f"--user={self.user}",
            "--default-character-set=utf8mb4",
            "--batch",
            "--raw",
        ]
        if skip_names:
            cmd.append("--skip-column-names")
        if force:
            cmd.append("--force")
        if self.password:
            cmd.append(f"--password={self.password}")
        else:
            cmd.append("--skip-password")
        if db:
            cmd.append(db)
        return cmd

    def run(self, sql, db=SCHEMA, force=False):
        cmd = self._cmd(db=db, force=force) + ["-e", sql]
        proc = subprocess.run(
            cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120
        )
        return Result(cmd, proc.returncode, proc.stdout, proc.stderr)

    def run_file(self, path, db=SCHEMA):
        cmd = self._cmd(db=db)
        with open(path, "r", encoding="utf-8") as fh:
            proc = subprocess.run(
                cmd, stdin=fh, capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=120,
            )
        return Result(cmd, proc.returncode, proc.stdout, proc.stderr)

    def rows(self, sql, db=SCHEMA):
        res = self.run(sql, db=db)
        if not res.ok:
            raise AssertionError(f"SQL 执行失败：{res.stderr.strip()}\nSQL: {sql}")
        lines = [ln for ln in res.stdout.replace("\r\n", "\n").split("\n") if ln != ""]
        return [ln.split("\t") for ln in lines]

    def scalar(self, sql, db=SCHEMA):
        rows = self.rows(sql, db=db)
        return rows[0][0] if rows else None

    def one(self, sql, db=SCHEMA):
        rows = self.rows(sql, db=db)
        return rows[0] if rows else None

    def insert_id(self, sql, db=SCHEMA):
        res = self.run(sql + "\nSELECT LAST_INSERT_ID();", db=db)
        if not res.ok:
            raise AssertionError(f"插入失败：{res.stderr.strip()}\nSQL: {sql}")
        return int(res.stdout.strip().splitlines()[-1])

    def expect_error(self, sql, expected_code, db=SCHEMA, note=""):
        res = self.run(sql, db=db)
        if res.ok:
            raise AssertionError(f"预期报错 {expected_code}，实际执行成功。{note}")
        match = re.search(r"ERROR (\d+)", res.stderr)
        actual = int(match.group(1)) if match else None
        if actual != expected_code:
            raise AssertionError(
                f"预期错误码 {expected_code}，实际 {actual}：{res.stderr.strip()}"
            )
        # mysql CLI 会额外打印 password 警告，取真正的 ERROR 行作为证据
        lines = [
            ln for ln in res.stderr.splitlines()
            if ln.strip() and not ln.startswith("mysql: [Warning]")
        ]
        line = next((ln for ln in lines if re.search(r"ERROR \d+", ln)), lines[0] if lines else "")
        return f"按预期拒绝：{line}"


def load_query(name, replacements=None):
    text = (QUERIES / name).read_text(encoding="utf-8")
    for old, new in (replacements or {}).items():
        text = text.replace(old, new)
    return text


def run_query_file(db, name, replacements=None, db_name=SCHEMA):
    path = QUERIES / name
    text = load_query(name, replacements)
    tmp = ROOT / "artifacts" / "_tmp_query.sql"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_text(text, encoding="utf-8")
    try:
        return db.run_file(tmp, db=db_name)
    finally:
        tmp.unlink(missing_ok=True)


def assert_eq(actual, expected, label):
    if actual != expected:
        raise AssertionError(f"{label}：预期 {expected!r}，实际 {actual!r}")
    return f"{label}={actual!r}"


# ---------------------------------------------------------------------------
# 用例
# ---------------------------------------------------------------------------

@test("W1-D01", "核心表齐全", "迁移脚本创建 6 张表")
def test_tables(db):
    rows = db.rows(
        "SELECT table_name FROM information_schema.tables "
        f"WHERE table_schema = '{SCHEMA}' ORDER BY table_name;"
    )
    names = [r[0] for r in rows]
    expected = ["problem", "problem_tag", "submission", "tag", "test_case", "user"]
    assert_eq(names, expected, "表清单")
    return "6 张表：" + ", ".join(names)


@test("W1-D02", "角色账号种子", "管理员/教师/学生数量与状态")
def test_seed_users(db):
    rows = db.rows("SELECT role, COUNT(*) FROM `user` GROUP BY role ORDER BY role;")
    got = {r[0]: int(r[1]) for r in rows}
    assert_eq(got, {"ADMIN": 1, "TEACHER": 2, "STUDENT": 3}, "角色分布")
    active = int(db.scalar("SELECT COUNT(*) FROM `user` WHERE status = 'ACTIVE';"))
    assert_eq(active, 6, "启用账号数")
    return "ADMIN=1, TEACHER=2, STUDENT=3，全部 ACTIVE"


@test("W1-D03", "题目种子与草稿", "已发布 3 题、草稿 1 题")
def test_seed_problems(db):
    pub = int(db.scalar("SELECT COUNT(*) FROM problem WHERE is_published = 1;"))
    draft = int(db.scalar("SELECT COUNT(*) FROM problem WHERE is_published = 0;"))
    assert_eq(pub, 3, "已发布题目")
    assert_eq(draft, 1, "草稿题目")
    row = db.one("SELECT is_published FROM problem WHERE id = 104;")
    assert_eq(row[0], "0", "104 草稿标记")
    return "已发布 3 题，草稿 1 题（104）"


@test("W1-D04", "测试点种子完整性", "每题样例/隐藏数量与 case_no 连续")
def test_seed_cases(db):
    rows = db.rows(
        "SELECT problem_id, COUNT(*), SUM(is_sample = 1), MIN(case_no), MAX(case_no) "
        "FROM test_case GROUP BY problem_id ORDER BY problem_id;"
    )
    got = {r[0]: tuple(int(x) for x in r[1:]) for r in rows}
    assert_eq(
        got,
        {
            "101": (6, 2, 1, 6),
            "102": (6, 2, 1, 6),
            "103": (5, 2, 1, 5),
            "104": (1, 0, 1, 1),
        },
        "测试点分布",
    )
    for pid, (count, _sample, lo, hi) in got.items():
        if lo != 1 or hi != count:
            raise AssertionError(f"题目 {pid} 的 case_no 不连续：{lo}..{hi}，共 {count}")
    return "101/102 各 6 点（2 样例）、103 共 5 点（2 样例）、104 共 1 点"


@test("W1-D05", "用户名唯一", "重复 username 被唯一索引拒绝")
def test_uq_username(db):
    ev = db.expect_error(
        "INSERT INTO `user` (username, password_hash, display_name, role) "
        "VALUES ('stu_lin', 'x', '重复用户', 'STUDENT');",
        1062,
    )
    return ev


@test("W1-D06", "用户名大小写不敏感唯一", "STU_LIN 与 stu_lin 冲突")
def test_uq_username_ci(db):
    ev = db.expect_error(
        "INSERT INTO `user` (username, password_hash, display_name, role) "
        "VALUES ('STU_LIN', 'x', '大小写重复', 'STUDENT');",
        1062,
    )
    return ev


@test("W1-D07", "学号唯一且可空", "重复学号拒绝，教师 NULL 不冲突")
def test_uq_student_no(db):
    ev = db.expect_error(
        "INSERT INTO `user` (username, password_hash, display_name, role, student_no) "
        "VALUES ('dup_no', 'x', '重复学号', 'STUDENT', '2023150101');",
        1062,
    )
    new_id = db.insert_id(
        "INSERT INTO `user` (username, password_hash, display_name, role, student_no) "
        "VALUES ('teacher_tmp', 'x', '临时教师', 'TEACHER', NULL);"
    )
    nulls = int(db.scalar("SELECT COUNT(*) FROM `user` WHERE student_no IS NULL;"))
    db.run(f"DELETE FROM `user` WHERE id = {new_id};")
    assert nulls >= 3, f"教师管理员 student_no 应为 NULL，实际非空计数异常：{nulls}"
    return ev + f"；教师 NULL 学号可插入（临时 id={new_id}，已清理）"


@test("W1-D08", "题目内测试点序号唯一", "同一题重复 case_no 拒绝，不同题可复用")
def test_uq_case_no(db):
    ev = db.expect_error(
        "INSERT INTO test_case (problem_id, case_no, input_data, expected_output) "
        "VALUES (101, 1, 'x', 'y');",
        1062,
    )
    tmp_id = db.insert_id(
        "INSERT INTO test_case (problem_id, case_no, input_data, expected_output) "
        "VALUES (102, 99, 'x', 'y');"
    )
    db.run(f"DELETE FROM test_case WHERE id = {tmp_id};")
    return ev + "；题目 102 可使用 case_no=99（已清理）"


@test("W1-D09", "提交外键：题目", "不存在的 problem_id 被拒绝")
def test_fk_problem(db):
    return db.expect_error(
        "INSERT INTO submission (user_id, problem_id, language, source_code) "
        "VALUES (4, 999999, 'PYTHON', 'print(1)');",
        1452,
    )


@test("W1-D10", "提交外键：用户", "不存在的 user_id 被拒绝")
def test_fk_user(db):
    return db.expect_error(
        "INSERT INTO submission (user_id, problem_id, language, source_code) "
        "VALUES (999999, 101, 'PYTHON', 'print(1)');",
        1452,
    )


@test("W1-D11", "角色取值受 CHECK 约束", "非法角色 SUPER 被拒绝")
def test_ck_role(db):
    return db.expect_error(
        "INSERT INTO `user` (username, password_hash, display_name, role) "
        "VALUES ('bad_role_user', 'x', '非法角色', 'SUPER');",
        3819,
    )


@test("W1-D12", "提交状态受 CHECK 约束", "非法状态 PENDING 被拒绝")
def test_ck_status(db):
    return db.expect_error(
        "INSERT INTO submission (user_id, problem_id, language, source_code, status) "
        "VALUES (4, 101, 'PYTHON', 'print(1)', 'PENDING');",
        3819,
    )


@test("W1-D13", "状态与判定时间一致性", "终态必须带 judged_at，排队态不得带")
def test_ck_judged_at(db):
    ev1 = db.expect_error(
        "INSERT INTO submission (user_id, problem_id, language, source_code, status) "
        "VALUES (4, 101, 'PYTHON', 'print(1)', 'AC');",
        3819,
        note="AC 缺 judged_at",
    )
    ev2 = db.expect_error(
        "INSERT INTO submission (user_id, problem_id, language, source_code, status, judged_at) "
        "VALUES (4, 101, 'PYTHON', 'print(1)', 'QUEUED', NOW(3));",
        3819,
        note="QUEUED 带 judged_at",
    )
    return ev1 + "；" + ev2


@test("W1-D14", "学生题目列表不泄露草稿", "q02 只返回 3 道已发布题")
def test_problem_list_visibility(db):
    res = run_query_file(db, "q02_problem_list_student.sql")
    if not res.ok:
        raise AssertionError(f"q02 执行失败：{res.stderr}")
    lines = [ln for ln in res.stdout.replace("\r\n", "\n").split("\n") if ln]
    ids = [ln.split("\t")[0] for ln in lines]
    assert_eq(ids, ["101", "102", "103"], "学生可见题目 id")
    assert "104" not in res.stdout, "草稿题 104 出现在学生列表"
    return "返回题目 101/102/103，草稿 104 不可见"


@test("W1-D15", "学生详情只返回样例", "q03 不包含隐藏测试点内容")
def test_sample_visibility(db):
    res = run_query_file(db, "q03_problem_detail_student.sql")
    if not res.ok:
        raise AssertionError(f"q03 执行失败：{res.stderr}")
    if "4000000000" in res.stdout or "123456789 987654321" in res.stdout:
        raise AssertionError("学生详情返回了隐藏测试点内容")
    if "1 2" not in res.stdout or "-5 8" not in res.stdout:
        raise AssertionError("学生详情缺少应有的样例")
    draft = run_query_file(
        db, "q03_problem_detail_student.sql",
        replacements={"SET @problem_id = 101;": "SET @problem_id = 104;"},
    )
    if not draft.ok:
        raise AssertionError(f"草稿详情查询失败：{draft.stderr}")
    body = draft.stdout.strip()
    if body:
        raise AssertionError(f"草稿题 104 对学生返回了内容：{body[:200]}")
    return "题目 101 仅 2 个样例，无隐藏内容；草稿 104 返回空"


@test("W1-D16", "WA→AC 提交链路可持久化", "两次提交编号不同，重连后仍可查")
def test_submission_flow(db):
    first = db.insert_id(
        "INSERT INTO submission (user_id, problem_id, language, source_code) "
        "VALUES (4, 101, 'PYTHON', 'a,b=map(int,input().split())\\nprint(a-b)\\n');"
    )
    second = None
    try:
        db.run(f"UPDATE submission SET status='RUNNING' WHERE id={first};")
        upd = db.run(
            "UPDATE submission SET status='WA', score=0, time_used_ms=9, memory_used_kb=8192, "
            f"judged_at=NOW(3) WHERE id={first} AND status IN ('QUEUED','RUNNING','SYSTEM_ERROR');"
        )
        assert upd.ok, upd.stderr

        second = db.insert_id(
            "INSERT INTO submission (user_id, problem_id, language, source_code) "
            "VALUES (4, 101, 'PYTHON', 'a,b=map(int,input().split())\\nprint(a+b)\\n');"
        )
        db.run(f"UPDATE submission SET status='RUNNING' WHERE id={second};")
        upd2 = db.run(
            "UPDATE submission SET status='AC', score=100, time_used_ms=8, memory_used_kb=8192, "
            f"judged_at=NOW(3) WHERE id={second} AND status IN ('QUEUED','RUNNING','SYSTEM_ERROR');"
        )
        assert upd2.ok, upd2.stderr

        # 源码含换行，查询时压成一行，避免按行解析时被拆成多条记录
        rows = db.rows(
            "SELECT id, status, score, "
            "REPLACE(source_code, CHAR(10), ' ') AS source_one_line FROM submission "
            f"WHERE user_id=4 AND problem_id=101 AND id IN ({first},{second}) ORDER BY id;"
        )
        assert_eq(len(rows), 2, "新提交条数")
        assert_eq([r[1] for r in rows], ["WA", "AC"], "状态顺序")
        assert "print(a-b)" in rows[0][3] and "print(a+b)" in rows[1][3], "两份源码应分别保留"
        assert first != second, "两次提交编号应不同"

        # 每次 db.rows 都是新连接，这里相当于“刷新/重连后查询”
        history = db.rows(
            "SELECT id, status FROM submission WHERE user_id=4 AND problem_id=101 ORDER BY id;"
        )
        assert_eq(len(history), 4, "含种子记录的历史条数")
        return f"提交 {first}=WA、{second}=AC，源码分别保留，重连查询仍为 4 条历史"
    finally:
        ids = ",".join(str(x) for x in (first, second) if x is not None)
        db.run(f"DELETE FROM submission WHERE id IN ({ids});")


@test("W1-D17", "终态不可被迟到回报覆盖", "AC 后重复/乱序回报更新 0 行")
def test_terminal_guard(db):
    sid = db.insert_id(
        "INSERT INTO submission (user_id, problem_id, language, source_code) "
        "VALUES (5, 101, 'PYTHON', 'print(1)\\n');"
    )
    try:
        ok = db.run(
            "UPDATE submission SET status='AC', score=100, judged_at=NOW(3) "
            f"WHERE id={sid} AND status IN ('QUEUED','RUNNING','SYSTEM_ERROR');"
        )
        assert ok.ok, ok.stderr
        bad = db.run(
            "UPDATE submission SET status='WA', score=0, judged_at=NOW(3) "
            f"WHERE id={sid} AND status IN ('QUEUED','RUNNING','SYSTEM_ERROR');"
            "\nSELECT ROW_COUNT();"
        )
        assert bad.ok, bad.stderr
        late_rows = int(bad.stdout.strip().splitlines()[-1])
        assert_eq(late_rows, 0, "迟到 WA 的受影响行数")
        final = db.one(f"SELECT status, score FROM submission WHERE id={sid};")
        assert_eq(final, ["AC", "100"], "迟到 WA 后的最终状态")
        dup = db.run(
            "UPDATE submission SET status='AC', score=100, judged_at=NOW(3) "
            f"WHERE id={sid} AND status IN ('QUEUED','RUNNING','SYSTEM_ERROR');"
            "\nSELECT ROW_COUNT();"
        )
        assert dup.ok, dup.stderr
        dup_rows = int(dup.stdout.strip().splitlines()[-1])
        assert_eq(dup_rows, 0, "重复 AC 的受影响行数")
        final2 = db.one(f"SELECT status, score FROM submission WHERE id={sid};")
        assert_eq(final2, ["AC", "100"], "重复 AC 后的最终状态")
        return "AC 后迟到 WA 影响 0 行、重复 AC 影响 0 行，最终仍为 AC/100"
    finally:
        db.run(f"DELETE FROM submission WHERE id={sid};")


@test("W1-D18", "评测故障可重试且不计错", "SYSTEM_ERROR → AC 允许，终态后仍锁定")
def test_judge_error_retry(db):
    sid = db.insert_id(
        "INSERT INTO submission (user_id, problem_id, language, source_code) "
        "VALUES (6, 102, 'PYTHON', 'print(1)\\n');"
    )
    try:
        db.run(f"UPDATE submission SET status='RUNNING' WHERE id={sid};")
        db.run(
            "UPDATE submission SET status='SYSTEM_ERROR', error_message='judge timeout', "
            f"judged_at=NOW(3) WHERE id={sid} AND status IN ('QUEUED','RUNNING','SYSTEM_ERROR');"
        )
        retry = db.run(
            "UPDATE submission SET status='AC', score=100, error_message=NULL, "
            f"judged_at=NOW(3) WHERE id={sid} AND status IN ('QUEUED','RUNNING','SYSTEM_ERROR');"
        )
        assert retry.ok, retry.stderr
        late = db.run(
            "UPDATE submission SET status='WA', score=0, "
            f"judged_at=NOW(3) WHERE id={sid} AND status IN ('QUEUED','RUNNING','SYSTEM_ERROR');"
            "\nSELECT ROW_COUNT();"
        )
        assert late.ok, late.stderr
        late_rows = int(late.stdout.strip().splitlines()[-1])
        assert_eq(late_rows, 0, "迟到 WA 的受影响行数")
        final = db.one(f"SELECT status, score FROM submission WHERE id={sid};")
        assert_eq(final, ["AC", "100"], "重试后最终状态")
        return "RUNNING→SYSTEM_ERROR→AC 成功；之后迟到 WA 影响 0 行"
    finally:
        db.run(f"DELETE FROM submission WHERE id={sid};")


@test("W1-D19", "提交历史按本人隔离", "q05 只返回指定学生的记录")
def test_history_ownership(db):
    res4 = run_query_file(db, "q05_submission_history.sql")
    if not res4.ok:
        raise AssertionError(f"q05 执行失败：{res4.stderr}")
    for line in [ln for ln in res4.stdout.replace("\r\n", "\n").split("\n") if ln]:
        assert_eq(line.split("\t")[1], "4", "历史记录 user_id")
    res5 = run_query_file(
        db, "q05_submission_history.sql",
        replacements={"SET @user_id = 4;": "SET @user_id = 5;", "SET @problem_id = 101;": "SET @problem_id = 101;"},
    )
    if not res5.ok:
        raise AssertionError(f"q05 (学生5) 执行失败：{res5.stderr}")
    if res5.stdout.strip():
        raise AssertionError("学生 5 查询题目 101 的历史不应有记录")
    return "学生 4 仅见自己的 1001/1002；学生 5 查题目 101 为空"


@test("W1-D20", "题目统计口径", "q07 的提交数/AC 数/通过率")
def test_statistics(db):
    res = run_query_file(db, "q07_problem_statistics.sql")
    if not res.ok:
        raise AssertionError(f"q07 执行失败：{res.stderr}")
    rows = [ln.split("\t") for ln in res.stdout.replace("\r\n", "\n").split("\n") if ln]
    stats = {r[0]: r for r in rows}
    assert_eq(stats["101"][5:9], ["2", "1", "1", "0.5000"], "101 统计")
    assert_eq(stats["102"][5:9], ["2", "1", "1", "0.5000"], "102 统计")
    assert_eq(stats["103"][5:9], ["1", "0", "0", "0.0000"], "103 统计")
    assert_eq(stats["104"][5:9], ["0", "0", "0", "NULL"], "104 统计")
    return "101/102 各 2 次提交 1 次 AC；103 1 次提交 0 AC；104 无提交"


@test("W1-D21", "登录查询与 BCrypt 哈希", "用户名大小写不敏感，哈希格式正确")
def test_login_lookup(db):
    res = run_query_file(db, "q01_login_lookup.sql")
    if not res.ok:
        raise AssertionError(f"q01 执行失败：{res.stderr}")
    row = res.stdout.strip().split("\t")
    assert_eq(row[1], "stu_lin", "登录名")
    assert_eq(row[4], "STUDENT", "角色")
    if not row[2].startswith("$2b$10$"):
        raise AssertionError(f"password_hash 不是 BCrypt：{row[2]}")
    upper = run_query_file(
        db, "q01_login_lookup.sql",
        replacements={"SET @username = 'stu_lin';": "SET @username = 'STU_LIN';"},
    )
    if not upper.ok or not upper.stdout.strip():
        raise AssertionError("大小写不同的用户名未查到账号")
    return "stu_lin / STU_LIN 均可查到，角色 STUDENT，BCrypt 哈希有效"


@test("W1-D22", "utf8mb4 中文与 Emoji", "中文题目名与 Emoji 可写入读回")
def test_utf8mb4(db):
    uid = db.insert_id(
        "INSERT INTO `user` (username, password_hash, display_name, role) "
        "VALUES ('utf8_tmp', 'x', '小林😀', 'STUDENT');"
    )
    row = db.one(f"SELECT display_name, CHAR_LENGTH(display_name), LENGTH(display_name) FROM `user` WHERE id={uid};")
    assert_eq(row[0], "小林😀", "显示名读回")
    assert_eq((int(row[1]), int(row[2])), (3, 10), "字符数/字节数")
    db.run(f"DELETE FROM `user` WHERE id={uid};")
    return "“小林😀”读回一致：3 字符、10 字节（Emoji 占 4 字节），utf8mb4 正常"


@test("W1-D23", "判题队列可消费", "q08 能取到 QUEUED 提交并加锁")
def test_judge_queue(db):
    sid = db.insert_id(
        "INSERT INTO submission (user_id, problem_id, language, source_code) "
        "VALUES (4, 101, 'PYTHON', 'print(0)\\n');"
    )
    try:
        res = run_query_file(db, "q08_judge_queue.sql")
        if not res.ok:
            raise AssertionError(f"q08 执行失败：{res.stderr}")
        ids = [ln.split("\t")[0] for ln in res.stdout.replace("\r\n", "\n").split("\n") if ln]
        if str(sid) not in ids:
            raise AssertionError(f"队列未取到提交 {sid}，实际 {ids}")
        return f"取到 QUEUED 提交 {sid}（FOR UPDATE SKIP LOCKED）"
    finally:
        db.run(f"DELETE FROM submission WHERE id={sid};")


# ---------------------------------------------------------------------------
# 执行与报告
# ---------------------------------------------------------------------------

def setup(db, drop=True):
    if drop:
        res = db.run(f"DROP DATABASE IF EXISTS {SCHEMA};", db=None)
        if not res.ok:
            raise RuntimeError(f"删除测试库失败：{res.stderr}")
        res = db.run(
            f"CREATE DATABASE {SCHEMA} CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;",
            db=None,
        )
        if not res.ok:
            raise RuntimeError(f"创建测试库失败：{res.stderr}")
    for path in (MIGRATION, SEED):
        res = db.run_file(path)
        if not res.ok:
            raise RuntimeError(f"执行 {path.name} 失败：{res.stderr}")


def write_report(path, env, results, started, finished):
    passed = sum(1 for r in results if r["ok"])
    failed = len(results) - passed
    lines = [
        "# 第 1 周数据测试报告",
        "",
        "> 由 `db/tests/run_data_tests.py` 自动生成，结果为真实 MySQL 执行记录。",
        "",
        "## 环境",
        "",
        f"- 执行时间：{started.strftime('%Y-%m-%d %H:%M:%S')} ～ {finished.strftime('%H:%M:%S')}",
        f"- MySQL：{env['version']}（{env['host']}:{env['port']}）",
        f"- 测试库：`{SCHEMA}`（每次运行重建）",
        f"- 迁移：`db/migrations/V1__core_schema.sql`",
        f"- 种子：`db/seed/seed_dev.sql`",
        "",
        "## 汇总",
        "",
        f"**{passed} 通过 / {failed} 失败 / 共 {len(results)} 项**",
        "",
        "| 编号 | 用例 | 验证点 | 结果 | 证据 |",
        "|---|---|---|---|---|",
    ]
    for item in results:
        status = "通过" if item["ok"] else "**失败**"
        evidence = item["evidence"].replace("|", "\\|").replace("\n", " ")
        lines.append(
            f"| {item['id']} | {item['title']} | {item['focus']} | {status} | {evidence} |"
        )
    if failed:
        lines += ["", "## 失败详情", ""]
        for item in results:
            if not item["ok"]:
                lines += [f"### {item['id']} {item['title']}", "", "```", item["evidence"], "```", ""]
    lines += [
        "",
        "## 覆盖说明",
        "",
        "- 约束类：用户名/学号/题内测试点序号唯一，外键，角色/状态/判定时间 CHECK；",
        "- 可见性：学生题目列表与详情不含草稿、隐藏测试点；",
        "- 状态机：WA→AC 链路、终态防覆盖、评测故障重试、判题队列消费；",
        "- 统计与登录：题目提交统计口径、BCrypt 哈希与大小写不敏感登录；",
        "- 字符集：utf8mb4 中文与 Emoji 往返。",
        "",
    ]
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="OJ 第 1 周数据测试")
    default_mysql = Path(os.environ.get("USERPROFILE", str(Path.home()))) / ".oj-mysql" / "mysql-8.0.29-winx64" / "bin" / "mysql.exe"
    parser.add_argument("--mysql", default=os.environ.get("OJ_MYSQL", str(default_mysql)))
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default="3307")
    parser.add_argument("--user", default="root")
    parser.add_argument("--password", default="")
    parser.add_argument("--report", default=str(ROOT / "docs" / "05-数据测试报告.md"))
    args = parser.parse_args()

    mysql_path = Path(args.mysql)
    if not mysql_path.exists():
        print(f"找不到 mysql CLI：{mysql_path}", file=sys.stderr)
        print("请先运行 scripts/install_mysql.ps1，或用 --mysql 指定路径。", file=sys.stderr)
        return 2

    db = Db(mysql_path, args.host, args.port, args.user, args.password)
    started = dt.datetime.now()
    print(f"[setup] 重建 {SCHEMA} 并执行迁移 + 种子 ...")
    setup(db)
    version = db.scalar("SELECT VERSION();", db=None)
    env = {"version": version, "host": args.host, "port": args.port}
    print(f"[setup] 完成，MySQL {version}")

    results = []
    for case in TESTS:
        result = {
            "id": case["id"], "title": case["title"], "focus": case["focus"],
            "ok": False, "evidence": "",
        }
        try:
            evidence = case["fn"](db)
            result["ok"] = True
            result["evidence"] = evidence or ""
            print(f"  PASS {case['id']} {case['title']}")
        except AssertionError as exc:
            result["evidence"] = str(exc)
            print(f"  FAIL {case['id']} {case['title']}: {exc}")
        except Exception as exc:  # noqa: BLE001
            result["evidence"] = f"{type(exc).__name__}: {exc}"
            print(f"  ERROR {case['id']} {case['title']}: {exc}")
        results.append(result)

    finished = dt.datetime.now()
    passed = sum(1 for r in results if r["ok"])
    print(f"\n[result] {passed}/{len(results)} 通过")
    write_report(args.report, env, results, started, finished)
    print(f"[report] {args.report}")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
