"""第 1 周数据模型（参考实现，正式表结构以 B 的迁移脚本为准）。

字段命名与 docs/接口清单-第1周.md 保持一致，避免 SQL 与 API 各叫一套。
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .constants import Role, SubmissionStatus, UserStatus, Visibility
from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "app_user"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    display_name: Mapped[str] = mapped_column(String(64), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False, default=Role.STUDENT, index=True)
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default=UserStatus.ACTIVE, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )


class Problem(Base):
    __tablename__ = "problem"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    statement: Mapped[str] = mapped_column(Text, nullable=False)
    difficulty: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    tags: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    visibility: Mapped[str] = mapped_column(
        String(16), nullable=False, default=Visibility.PUBLIC, index=True
    )
    time_limit_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=1000)
    memory_limit_kb: Mapped[int] = mapped_column(Integer, nullable=False, default=65536)
    created_by: Mapped[int] = mapped_column(
        ForeignKey("app_user.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, index=True
    )

    creator: Mapped[User] = relationship("User", lazy="joined")
    test_cases: Mapped[list["TestCase"]] = relationship(
        "TestCase",
        back_populates="problem",
        cascade="all, delete-orphan",
        order_by="TestCase.case_no",
    )


class TestCase(Base):
    __tablename__ = "test_case"
    __table_args__ = (Index("ux_test_case_problem_case_no", "problem_id", "case_no", unique=True),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    problem_id: Mapped[int] = mapped_column(
        ForeignKey("problem.id", ondelete="CASCADE"), nullable=False, index=True
    )
    case_no: Mapped[int] = mapped_column(Integer, nullable=False)
    input_data: Mapped[str] = mapped_column(Text, nullable=False, default="")
    expected_output: Mapped[str] = mapped_column(Text, nullable=False, default="")
    is_hidden: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)

    problem: Mapped[Problem] = relationship("Problem", back_populates="test_cases")


class Submission(Base):
    __tablename__ = "submission"
    __table_args__ = (
        Index("ix_submission_user_created", "user_id", "created_at"),
        Index("ix_submission_problem_status", "problem_id", "status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("app_user.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    problem_id: Mapped[int] = mapped_column(
        ForeignKey("problem.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    # 第 2 周启用：作业内提交与练习提交的区分，本周保留字段但拒绝传入。
    assignment_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    is_practice: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    language: Mapped[str] = mapped_column(String(32), nullable=False, default="python")
    code: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=SubmissionStatus.QUEUED, index=True
    )
    time_used_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    memory_kb: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # 只保存样例（is_hidden=False）的逐点结果；E 不得把隐藏点信息放进该字段。
    sample_results: Mapped[list | None] = mapped_column(JSON, nullable=True)
    # E 的原始错误信息仅供管理员/排障，学生响应不下发。
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, index=True
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    problem: Mapped[Problem] = relationship("Problem", lazy="joined")
    submitter: Mapped[User] = relationship("User", lazy="joined")


class AppSetting(Base):
    """键值配置。目前只放「系统管理员是谁」这一项，转让权限时改它。"""

    __tablename__ = "app_setting"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(String(255), nullable=False)