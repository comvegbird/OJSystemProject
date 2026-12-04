"""提交与本人结果查询。状态由 E 的回报推进，本模块不改判定。"""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..config import settings
from ..constants import MAX_DB_ID, MAX_PAGE, ErrorCode, SubmissionStatus
from ..database import get_db
from ..deps import get_current_user, require_student
from ..errors import BizError
from ..models import Problem, Submission, User
from ..schemas import (
    ApiResponse,
    Page,
    SubmissionCreate,
    SubmissionCreated,
    SubmissionDetail,
    SubmissionListItem,
)
from ..services import (
    build_submission_detail,
    build_submission_item,
    get_visible_problem_or_404,
    get_visible_submission_or_404,
)

router = APIRouter(tags=["提交"])


def _validate_language(language: str) -> str:
    language = language.strip().lower()
    if language != settings.course_language:
        raise BizError(
            400,
            ErrorCode.INVALID_PARAM,
            f"当前仅支持 {settings.course_language} 语言提交",
        )
    return language


@router.post(
    "/submissions",
    response_model=ApiResponse[SubmissionCreated],
    status_code=status.HTTP_201_CREATED,
    summary="提交代码（返回提交编号）",
)
def create_submission(
    payload: SubmissionCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ApiResponse[SubmissionCreated]:
    # 学生做题；教师/管理员可以提交来测题，但排行榜只统计学生（见 admin.build_rank）
    if payload.assignment_id is not None:
        raise BizError(
            400,
            ErrorCode.INVALID_PARAM,
            "作业提交将在第 2 周启用，当前请省略 assignmentId",
        )

    language = _validate_language(payload.language)
    if len(payload.code.encode("utf-8")) > settings.max_code_bytes:
        raise BizError(
            400,
            ErrorCode.INVALID_PARAM,
            f"代码长度不能超过 {settings.max_code_bytes} 字节",
        )
    if not payload.code.strip():
        raise BizError(400, ErrorCode.INVALID_PARAM, "代码不能为空")

    # 学生只能对可见题目提交；class 题目未接入班级前按 404 处理，避免猜 ID。
    problem = get_visible_problem_or_404(db, user, payload.problem_id)

    submission = Submission(
        user_id=user.id,
        problem_id=problem.id,
        language=language,
        code=payload.code,
        status=SubmissionStatus.QUEUED,
        is_practice=False,
        created_at=datetime.now(timezone.utc),
    )
    db.add(submission)
    db.commit()
    db.refresh(submission)

    return ApiResponse[SubmissionCreated](
        data=SubmissionCreated(
            id=submission.id,
            status=submission.status,
            created_at=submission.created_at,
        )
    )


@router.get(
    "/me/submissions",
    response_model=ApiResponse[Page[SubmissionListItem]],
    summary="本人历史提交",
)
def list_my_submissions(
    page: int = Query(default=1, ge=1, le=MAX_PAGE),
    page_size: int = Query(
        default=settings.default_page_size,
        ge=1,
        le=settings.max_page_size,
        alias="pageSize",
    ),
    status_filter: str | None = Query(default=None, alias="status", max_length=32),
    problem_id: int | None = Query(default=None, alias="problemId", gt=0, le=MAX_DB_ID),
    keyword: str | None = Query(default=None, max_length=100),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ApiResponse[Page[SubmissionListItem]]:
    conditions = [Submission.user_id == user.id]
    if status_filter is not None:
        if status_filter not in SubmissionStatus.ALL:
            raise BizError(400, ErrorCode.INVALID_PARAM, "status 取值不合法")
        conditions.append(Submission.status == status_filter)
    if problem_id is not None:
        conditions.append(Submission.problem_id == problem_id)

    # 关键字按「题目名或题号」过滤，方便在几十上百条记录里定位
    if keyword and keyword.strip():
        kw = keyword.strip()
        like = f"%{kw}%"
        title_match = select(Problem.id).where(Problem.title.like(like))
        sub_conditions = [Submission.problem_id.in_(title_match)]
        if kw.isdigit():
            sub_conditions.append(Submission.problem_id == int(kw))
        conditions.append(or_(*sub_conditions))

    total = int(
        db.scalar(select(func.count()).select_from(Submission).where(*conditions)) or 0
    )
    rows = db.scalars(
        select(Submission)
        .where(*conditions)
        .order_by(Submission.created_at.desc(), Submission.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    items = [build_submission_item(row) for row in rows]

    return ApiResponse[Page[SubmissionListItem]](
        data=Page[SubmissionListItem](
            items=items, page=page, page_size=page_size, total=total
        )
    )


@router.get(
    "/submissions/{submission_id}",
    response_model=ApiResponse[SubmissionDetail],
    summary="单次提交结果（本人或管理员）",
)
def get_submission(
    submission_id: int = Path(gt=0, le=MAX_DB_ID),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ApiResponse[SubmissionDetail]:
    submission = get_visible_submission_or_404(db, user, submission_id)
    return ApiResponse[SubmissionDetail](data=build_submission_detail(db, submission, user))
