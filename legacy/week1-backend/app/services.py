"""题目可见性与响应组装。

权限口径（第 1 周）：
- 学生：只能看 public 题目；class 题目在第 2 周接入班级后开放。
- 教师：public + 自己创建的题目。
- 管理员：全部。
不可见一律按 404 处理，避免通过猜 ID 判断题目是否存在。
"""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .constants import ErrorCode, Role, Visibility
from .errors import BizError
from .models import Problem, Submission, TestCase, User
from .schemas import (
    CreatorOut,
    ProblemDetail,
    ProblemSampleOut,
    SampleResult,
    SubmissionDetail,
    SubmissionListItem,
)


def can_view_problem(viewer: User, problem: Problem) -> bool:
    if viewer.role == Role.ADMIN:
        return True
    if problem.created_by == viewer.id:
        return True
    if problem.visibility == Visibility.PUBLIC:
        return True
    # TODO(第 2 周)：class 题目按班级成员/任课教师放行。
    return False


def get_visible_problem_or_404(db: Session, viewer: User, problem_id: int) -> Problem:
    problem = db.get(Problem, problem_id)
    if problem is None or not can_view_problem(viewer, problem):
        raise BizError(404, ErrorCode.NOT_FOUND, "题目不存在")
    return problem


def can_manage_problem(viewer: User, problem: Problem) -> bool:
    return viewer.role == Role.ADMIN or problem.created_by == viewer.id


def build_problem_detail(db: Session, problem: Problem, viewer: User) -> ProblemDetail:
    cases = db.scalars(
        select(TestCase)
        .where(TestCase.problem_id == problem.id)
        .order_by(TestCase.case_no)
    ).all()
    samples = [
        ProblemSampleOut(
            case_no=case.case_no,
            input=case.input_data,
            output=case.expected_output,
            explanation=case.explanation,
        )
        for case in cases
        if not case.is_hidden
    ]
    hidden_count: int | None = None
    if can_manage_problem(viewer, problem):
        hidden_count = sum(1 for case in cases if case.is_hidden)

    return ProblemDetail(
        id=problem.id,
        title=problem.title,
        difficulty=problem.difficulty,
        tags=list(problem.tags or []),
        visibility=problem.visibility,
        created_at=problem.created_at,
        statement=problem.statement,
        time_limit_ms=problem.time_limit_ms,
        memory_limit_kb=problem.memory_limit_kb,
        samples=samples,
        created_by=CreatorOut(
            id=problem.creator.id, display_name=problem.creator.display_name
        ),
        hidden_test_case_count=hidden_count,
    )


def count_sample_cases(db: Session, problem_id: int) -> int:
    return int(
        db.scalar(
            select(func.count())
            .select_from(TestCase)
            .where(TestCase.problem_id == problem_id, TestCase.is_hidden.is_(False))
        )
        or 0
    )


def can_view_submission(viewer: User, submission: Submission) -> bool:
    return viewer.role == Role.ADMIN or submission.user_id == viewer.id


def get_visible_submission_or_404(db: Session, viewer: User, submission_id: int) -> Submission:
    submission = db.get(Submission, submission_id)
    if submission is None:
        raise BizError(404, ErrorCode.NOT_FOUND, "提交不存在")
    if not can_view_submission(viewer, submission):
        # 资源存在但无权查看，按约定用 403，与“题目不可见用 404”区分。
        raise BizError(403, ErrorCode.FORBIDDEN, "无权查看该提交")
    return submission


def _sample_passed(results: list[SampleResult] | None) -> int | None:
    if results is None:
        return None
    return sum(1 for item in results if item.passed)


def build_submission_detail(
    db: Session, submission: Submission, viewer: User
) -> SubmissionDetail:
    raw_results = submission.sample_results
    results = (
        [SampleResult.model_validate(item) for item in raw_results]
        if raw_results is not None
        else None
    )
    return SubmissionDetail(
        id=submission.id,
        problem_id=submission.problem_id,
        problem_title=submission.problem.title,
        language=submission.language,
        status=submission.status,
        code=submission.code,
        time_used_ms=submission.time_used_ms,
        memory_kb=submission.memory_kb,
        sample_results=results,
        sample_passed=_sample_passed(results),
        sample_total=count_sample_cases(db, submission.problem_id),
        # 原始错误可能带隐藏测试点信息，只给管理员排障。
        error_message=submission.error_message if viewer.role == Role.ADMIN else None,
        created_at=submission.created_at,
        started_at=submission.started_at,
        finished_at=submission.finished_at,
    )


def build_submission_item(submission: Submission) -> SubmissionListItem:
    return SubmissionListItem(
        id=submission.id,
        problem_id=submission.problem_id,
        problem_title=submission.problem.title,
        language=submission.language,
        status=submission.status,
        time_used_ms=submission.time_used_ms,
        memory_kb=submission.memory_kb,
        created_at=submission.created_at,
        finished_at=submission.finished_at,
    )
