"""API 数据结构。对外 JSON 一律 camelCase，Python 内部 snake_case。"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Annotated, Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer, field_validator

from .config import settings
from .constants import MAX_DB_ID


def to_camel(name: str) -> str:
    head, *tail = name.split("_")
    return head + "".join(word.capitalize() for word in tail)


def iso_utc(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


UtcDatetime = Annotated[
    datetime,
    PlainSerializer(iso_utc, return_type=str, when_used="json"),
]
OptionalUtcDatetime = Annotated[
    datetime | None,
    PlainSerializer(
        lambda value: iso_utc(value) if value is not None else None,
        return_type=str | None,
        when_used="json",
    ),
]


class ApiModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
    )


class StrictModel(ApiModel):
    """请求体：拒绝未约定字段，避免前后端字段拼错被静默忽略。"""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
        extra="forbid",
    )


T = TypeVar("T")


class ApiResponse(ApiModel, Generic[T]):
    code: int = 0
    message: str = "ok"
    data: T | None = None


class Page(ApiModel, Generic[T]):
    items: list[T]
    page: int
    page_size: int
    total: int


# ---------- 登录与用户 ----------


class LoginRequest(StrictModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


class UserOut(ApiModel):
    id: int
    username: str
    display_name: str
    role: str
    status: str


class LoginData(ApiModel):
    token: str
    token_type: str = "Bearer"
    expires_in: int
    user: UserOut


# ---------- 题目 ----------


class SampleIn(StrictModel):
    input: str = Field(max_length=10_000)
    output: str = Field(max_length=10_000)
    explanation: str | None = Field(default=None, max_length=2_000)


class HiddenCaseIn(StrictModel):
    input: str = Field(max_length=10_000)
    output: str = Field(max_length=10_000)


class ProblemCreate(StrictModel):
    title: str = Field(min_length=1, max_length=200)
    statement: str = Field(min_length=1, max_length=20_000)
    difficulty: int = Field(default=1, ge=1, le=4)
    tags: list[str] = Field(default_factory=list, max_length=10)
    samples: list[SampleIn] = Field(min_length=1, max_length=10)
    hidden_test_cases: list[HiddenCaseIn] = Field(default_factory=list, max_length=50)
    visibility: Literal["public", "class", "hidden"] = "public"
    time_limit_ms: int = Field(default=1000, ge=100, le=10_000)
    memory_limit_kb: int = Field(default=65536, ge=1024, le=1_048_576)

    @field_validator("title", "statement")
    @classmethod
    def _strip_required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("不能为空")
        return value

    @field_validator("tags")
    @classmethod
    def _clean_tags(cls, tags: list[str]) -> list[str]:
        cleaned: list[str] = []
        for tag in tags:
            tag = tag.strip()
            if not tag:
                continue
            if len(tag) > 20:
                raise ValueError("单个标签不能超过 20 个字符")
            if tag not in cleaned:
                cleaned.append(tag)
        return cleaned


class CreatorOut(ApiModel):
    id: int
    display_name: str


class ProblemListItem(ApiModel):
    id: int
    title: str
    difficulty: int
    tags: list[str]
    visibility: str
    created_at: UtcDatetime
    # 当前账号能否管理这道题（出题人本人或管理员），前端据此决定是否显示上下架按钮
    can_manage: bool = False


class ProblemSampleOut(ApiModel):
    case_no: int
    input: str
    output: str
    explanation: str | None = None


class ProblemDetail(ProblemListItem):
    statement: str
    time_limit_ms: int
    memory_limit_kb: int
    samples: list[ProblemSampleOut]
    created_by: CreatorOut
    # 仅出题教师本人/管理员可见；学生恒为 null，隐藏测试内容任何情况都不下发。
    hidden_test_case_count: int | None = None


# ---------- 提交 ----------


class SubmissionCreate(StrictModel):
    problem_id: int = Field(gt=0, le=MAX_DB_ID)
    code: str = Field(min_length=1, max_length=200_000)
    language: str = Field(default_factory=lambda: settings.course_language, max_length=32)
    # 第 2 周启用；本周显式传入会得到 400，避免被静默忽略。
    assignment_id: int | None = Field(default=None, gt=0, le=MAX_DB_ID)


class SubmissionCreated(ApiModel):
    id: int
    status: str
    created_at: UtcDatetime


class SampleResult(ApiModel):
    case_no: int
    passed: bool
    time_used_ms: int | None = None


class SubmissionDetail(ApiModel):
    id: int
    problem_id: int
    problem_title: str
    language: str
    status: str
    code: str
    time_used_ms: int | None = None
    memory_kb: int | None = None
    sample_results: list[SampleResult] | None = None
    sample_passed: int | None = None
    sample_total: int | None = None
    error_message: str | None = None
    created_at: UtcDatetime
    started_at: OptionalUtcDatetime = None
    finished_at: OptionalUtcDatetime = None


class SubmissionListItem(ApiModel):
    id: int
    problem_id: int
    problem_title: str
    language: str
    status: str
    time_used_ms: int | None = None
    memory_kb: int | None = None
    created_at: UtcDatetime
    finished_at: OptionalUtcDatetime = None


# ---------- 内部：E 的回报与拉取 ----------


class CallbackSampleResult(StrictModel):
    case_no: int = Field(ge=1, le=1_000_000)
    passed: bool
    time_used_ms: int | None = Field(default=None, ge=0)


class JudgeCallbackRequest(StrictModel):
    submission_id: int = Field(gt=0, le=MAX_DB_ID)
    status: Literal["RUNNING", "AC", "WA", "TLE", "MLE", "RE", "SYSTEM_ERROR"]
    time_used_ms: int | None = Field(default=None, ge=0, le=3_600_000)
    memory_kb: int | None = Field(default=None, ge=0, le=4_194_304)
    sample_results: list[CallbackSampleResult] | None = Field(default=None, max_length=20)
    # 仅供管理员排障；学生响应永不包含该字段内容。
    error_message: str | None = Field(default=None, max_length=2_000)


class JudgeCallbackResult(ApiModel):
    submission_id: int
    accepted: bool
    duplicate: bool = False
    current_status: str
    ignored_reason: str | None = None


class ClaimRequest(StrictModel):
    limit: int = Field(default=1, ge=1, le=10)


class JudgeTestCase(ApiModel):
    case_no: int
    input: str
    expected_output: str
    is_hidden: bool


class JudgeTask(ApiModel):
    submission_id: int
    problem_id: int
    problem_title: str
    language: str
    code: str
    time_limit_ms: int
    memory_limit_kb: int
    test_cases: list[JudgeTestCase]


class ClaimData(ApiModel):
    tasks: list[JudgeTask]


# ---------- 题目编辑（教师/管理员） ----------


class ProblemUpdate(StrictModel):
    """部分更新：只改传了的字段，没传的保持原值。"""

    title: str | None = Field(default=None, min_length=1, max_length=200)
    statement: str | None = Field(default=None, min_length=1, max_length=20_000)
    difficulty: int | None = Field(default=None, ge=1, le=4)
    tags: list[str] | None = Field(default=None, max_length=10)
    samples: list[SampleIn] | None = Field(default=None, min_length=1, max_length=10)
    hidden_test_cases: list[HiddenCaseIn] | None = Field(default=None, max_length=50)
    visibility: Literal["public", "class", "hidden"] | None = None
    time_limit_ms: int | None = Field(default=None, ge=100, le=10_000)
    memory_limit_kb: int | None = Field(default=None, ge=1024, le=1_048_576)


# ---------- 管理员 ----------


class AdminUserItem(ApiModel):
    id: int
    username: str
    display_name: str
    role: str
    status: str
    created_at: UtcDatetime
    submission_count: int = 0
    is_super: bool = False


class AdminUserPatch(StrictModel):
    status: Literal["active", "disabled"] | None = None
    role: Literal["student", "teacher", "admin"] | None = None


class AdminSubmissionItem(ApiModel):
    id: int
    user_id: int
    username: str
    display_name: str
    problem_id: int
    problem_title: str
    language: str
    status: str
    time_used_ms: int | None = None
    memory_kb: int | None = None
    # 管理员可见的判题原始信息，学生/教师响应里恒为 null。
    error_message: str | None = None
    created_at: UtcDatetime


class AdminSubmissionDetail(AdminSubmissionItem):
    """提交记录详情：代码 + 逐样例结果。教师可看，errorMessage 仍只给管理员。"""

    code: str
    sample_passed: int | None = None
    sample_total: int = 0
    sample_results: list[SampleResult] | None = None
    finished_at: UtcDatetime | None = None


class RankItem(ApiModel):
    rank: int
    user_id: int
    username: str
    display_name: str
    solved: int
    submissions: int
    accepted: int


# ---------- 单题速度榜 ----------


class SpeedRankItem(ApiModel):
    rank: int
    user_id: int
    username: str
    display_name: str
    time_used_ms: int
    memory_kb: int | None = None
    submission_id: int
    created_at: UtcDatetime


# ---------- 批量建题 / 文档导入 ----------


class ProblemBatchCreate(StrictModel):
    problems: list[ProblemCreate] = Field(min_length=1, max_length=50)


class ProblemDraft(ApiModel):
    """从文档里解析出来、还没落库的草稿，前端确认后再提交。"""

    title: str
    statement: str
    samples: list[SampleIn]
    difficulty: int = 1
    tags: list[str] = Field(default_factory=list)


class ImportRequest(StrictModel):
    filename: str = Field(max_length=200)
    # .docx / .md / .txt 都以 base64 传来，后端统一解析
    content_base64: str


class ImportResult(ApiModel):
    drafts: list[ProblemDraft]
    warnings: list[str] = Field(default_factory=list)


# ---------- 新建成员 ----------


class UserCreate(StrictModel):
    username: str = Field(min_length=3, max_length=64)
    display_name: str = Field(min_length=1, max_length=64)
    role: Literal["student", "teacher", "admin"] = "student"
    password: str = Field(default="123456", min_length=6, max_length=128)


class TransferSuper(StrictModel):
    user_id: int = Field(gt=0, le=MAX_DB_ID)


class TagGroup(ApiModel):
    name: str
    tags: list[str]


class TagTaxonomy(ApiModel):
    groups: list[TagGroup]
    used: list[str]


class DeleteResult(ApiModel):
    deleted_user_id: int
    deleted_submissions: int = 0

