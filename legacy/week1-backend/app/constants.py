"""角色、状态等全局常量。第 1 周定下后四周不再改名。

提交状态与 E 的判题状态严格一一对应，API 只透出这些字符串。
"""

from __future__ import annotations

# 数据库主键是 64 位有符号整数；超出范围的输入应在参数校验层拒绝，
# 不能落到 SQLite 绑定层变成 OverflowError（500）。
MAX_DB_ID = 2**63 - 1
MAX_PAGE = 1_000_000


class Role:
    STUDENT = "student"
    TEACHER = "teacher"
    ADMIN = "admin"

    ALL = (STUDENT, TEACHER, ADMIN)


class UserStatus:
    ACTIVE = "active"
    DISABLED = "disabled"

    ALL = (ACTIVE, DISABLED)


class Visibility:
    PUBLIC = "public"
    CLASS = "class"
    HIDDEN = "hidden"   # 下架：仅出题人与管理员可见，学生端看不到

    ALL = (PUBLIC, CLASS, HIDDEN)


class SubmissionStatus:
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    AC = "AC"
    WA = "WA"
    TLE = "TLE"
    MLE = "MLE"
    RE = "RE"
    SYSTEM_ERROR = "SYSTEM_ERROR"

    ALL = (QUEUED, RUNNING, AC, WA, TLE, MLE, RE, SYSTEM_ERROR)
    TERMINAL = (AC, WA, TLE, MLE, RE, SYSTEM_ERROR)
    # 学生提交的失败终态才可能计入错题；SYSTEM_ERROR 不计。
    FAILED = (WA, TLE, MLE, RE)
    # E 的回报只允许运行中或终态，不允许把提交打回 QUEUED。
    CALLBACK_ALLOWED = (RUNNING, AC, WA, TLE, MLE, RE, SYSTEM_ERROR)

    RANK = {
        QUEUED: 0,
        RUNNING: 1,
        AC: 2,
        WA: 2,
        TLE: 2,
        MLE: 2,
        RE: 2,
        SYSTEM_ERROR: 2,
    }


class ErrorCode:
    OK = 0
    INVALID_PARAM = 40001
    UNAUTHENTICATED = 40101
    BAD_CREDENTIALS = 40102
    BAD_JUDGE_TOKEN = 40103
    FORBIDDEN = 40301
    ACCOUNT_DISABLED = 40302
    NOT_FOUND = 40401
    INTERNAL_ERROR = 50001
