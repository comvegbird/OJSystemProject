"""题目接口：教师录题、题目列表与详情。隐藏测试点内容不进入任何面向学生/教师的响应。

唯一会返回隐藏测试内容的出口是内部判题领题接口（需 X-Judge-Token）。
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..config import settings
from ..constants import MAX_DB_ID, MAX_PAGE, ErrorCode, Role, SubmissionStatus, Visibility
from ..database import get_db
from ..deps import get_current_user, require_teacher_or_admin
from ..errors import BizError
from ..importer import decode_upload, parse_drafts
from ..models import Problem, Submission, TestCase, User
from ..schemas import (
    ApiResponse,
    ImportRequest,
    ImportResult,
    Page,
    ProblemBatchCreate,
    ProblemCreate,
    ProblemDetail,
    ProblemListItem,
    ProblemUpdate,
    SpeedRankItem,
    TagGroup,
    TagTaxonomy,
)
from ..services import build_problem_detail, can_manage_problem, get_visible_problem_or_404
from ..taxonomy import groups_with_extras

router = APIRouter(prefix="/problems", tags=["题目"])


def _build_problem(payload: ProblemCreate, owner: User) -> Problem:
    """把一次录题请求组装成待落库的 Problem（含样例与隐藏点）。"""
    problem = Problem(
        title=payload.title,
        statement=payload.statement,
        difficulty=payload.difficulty,
        tags=payload.tags,
        visibility=payload.visibility,
        time_limit_ms=payload.time_limit_ms,
        memory_limit_kb=payload.memory_limit_kb,
        created_by=owner.id,
    )
    case_no = 1
    for sample in payload.samples:
        problem.test_cases.append(
            TestCase(
                case_no=case_no,
                input_data=sample.input,
                expected_output=sample.output,
                is_hidden=False,
                explanation=sample.explanation,
            )
        )
        case_no += 1
    for hidden in payload.hidden_test_cases:
        problem.test_cases.append(
            TestCase(
                case_no=case_no,
                input_data=hidden.input,
                expected_output=hidden.output,
                is_hidden=True,
            )
        )
        case_no += 1
    return problem


@router.post(
    "",
    response_model=ApiResponse[ProblemDetail],
    status_code=201,
    summary="教师录题",
)
def create_problem(
    payload: ProblemCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_teacher_or_admin),
) -> ApiResponse[ProblemDetail]:
    problem = _build_problem(payload, user)
    db.add(problem)
    db.commit()
    db.refresh(problem)
    return ApiResponse[ProblemDetail](data=build_problem_detail(db, problem, user))


@router.post(
    "/batch",
    response_model=ApiResponse[list[ProblemDetail]],
    status_code=201,
    summary="批量录题（一次提交多道，全部成功或全部回滚）",
)
def create_problems_batch(
    payload: ProblemBatchCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_teacher_or_admin),
) -> ApiResponse[list[ProblemDetail]]:
    created: list[Problem] = []
    try:
        for item in payload.problems:
            problem = _build_problem(item, user)
            db.add(problem)
            created.append(problem)
        db.commit()
    except Exception:
        db.rollback()
        raise
    for problem in created:
        db.refresh(problem)
    return ApiResponse[list[ProblemDetail]](
        data=[build_problem_detail(db, problem, user) for problem in created]
    )


@router.post(
    "/import",
    response_model=ApiResponse[ImportResult],
    summary="从文档解析题目草稿（不落库，返回给前端确认）",
)
def import_from_document(
    payload: ImportRequest,
    _user: User = Depends(require_teacher_or_admin),
) -> ApiResponse[ImportResult]:
    try:
        text = decode_upload(payload.filename, payload.content_base64)
    except ValueError as exc:
        raise BizError(400, ErrorCode.INVALID_PARAM, str(exc)) from None
    drafts, warnings = parse_drafts(text)
    if not drafts:
        raise BizError(400, ErrorCode.INVALID_PARAM, "没有从文档里解析出题目")
    return ApiResponse[ImportResult](
        data=ImportResult(drafts=drafts, warnings=warnings)
    )



@router.get(
    "",
    response_model=ApiResponse[Page[ProblemListItem]],
    summary="题目列表",
)
def list_problems(
    page: int = Query(default=1, ge=1, le=MAX_PAGE),
    page_size: int = Query(
        default=settings.default_page_size,
        ge=1,
        le=settings.max_page_size,
        alias="pageSize",
    ),
    keyword: str | None = Query(default=None, max_length=100),
    difficulty: int | None = Query(default=None, ge=1, le=4),
    tag: str | None = Query(default=None, max_length=20),
    author: str | None = Query(default=None, max_length=64),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ApiResponse[Page[ProblemListItem]]:
    stmt = select(Problem)
    if user.role == Role.STUDENT:
        stmt = stmt.where(Problem.visibility == Visibility.PUBLIC)
    elif user.role == Role.TEACHER:
        stmt = stmt.where(
            or_(
                Problem.visibility == Visibility.PUBLIC,
                Problem.created_by == user.id,
            )
        )
    # 管理员不加范围限制。

    if keyword:
        pattern = f"%{keyword.strip()}%"
        stmt = stmt.where(or_(Problem.title.like(pattern), Problem.statement.like(pattern)))
    if difficulty is not None:
        stmt = stmt.where(Problem.difficulty == difficulty)
    if author and author.strip():
        pattern = f"%{author.strip()}%"
        stmt = stmt.join(User, Problem.created_by == User.id).where(
            or_(User.username.like(pattern), User.display_name.like(pattern))
        )

    stmt = stmt.order_by(Problem.created_at.desc(), Problem.id.desc())
    problems = list(db.scalars(stmt).all())
    # 标签存 JSON，课程规模下在应用层过滤，分页总数才准确；B 可在正式库改为 JSON 索引查询。
    if tag and tag.strip():
        tag = tag.strip()
        problems = [p for p in problems if tag in (p.tags or [])]

    total = len(problems)
    start = (page - 1) * page_size
    page_items = problems[start : start + page_size]
    items = [
        ProblemListItem(
            id=problem.id,
            title=problem.title,
            difficulty=problem.difficulty,
            tags=list(problem.tags or []),
            visibility=problem.visibility,
            created_at=problem.created_at,
            can_manage=can_manage_problem(user, problem),
        )
        for problem in page_items
    ]
    return ApiResponse[Page[ProblemListItem]](
        data=Page[ProblemListItem](
            items=items, page=page, page_size=page_size, total=total
        )
    )


@router.get(
    "/tag-taxonomy",
    response_model=ApiResponse[TagTaxonomy],
    summary="知识点标签分类（预置分类 + 题库里已使用的自定义标签）",
)
def tag_taxonomy(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ApiResponse[TagTaxonomy]:
    stmt = select(Problem)
    if user.role == Role.STUDENT:
        stmt = stmt.where(Problem.visibility == Visibility.PUBLIC)
    elif user.role == Role.TEACHER:
        stmt = stmt.where(
            or_(Problem.visibility == Visibility.PUBLIC, Problem.created_by == user.id)
        )
    problems = db.scalars(stmt).all()
    used = sorted({tag for problem in problems for tag in (problem.tags or []) if tag})

    groups = groups_with_extras(used)
    return ApiResponse[TagTaxonomy](
        data=TagTaxonomy(
            groups=[TagGroup(name=group["name"], tags=group["tags"]) for group in groups],
            used=used,
        )
    )


@router.get(
    "/tags",
    response_model=ApiResponse[list[str]],
    summary="全部标签（按当前账号可见范围统计，不受分页与筛选影响）",
)
def list_tags(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ApiResponse[list[str]]:
    stmt = select(Problem)
    if user.role == Role.STUDENT:
        stmt = stmt.where(Problem.visibility == Visibility.PUBLIC)
    elif user.role == Role.TEACHER:
        stmt = stmt.where(
            or_(Problem.visibility == Visibility.PUBLIC, Problem.created_by == user.id)
        )
    problems = db.scalars(stmt).all()
    tags = sorted({tag for problem in problems for tag in (problem.tags or []) if tag})
    return ApiResponse[list[str]](data=tags)


@router.get(
    "/{problem_id}/speed-rank",
    response_model=ApiResponse[list[SpeedRankItem]],
    summary="本题速度榜（每个用户取最快的一次 AC）",
)
def problem_speed_rank(
    problem_id: int = Path(gt=0, le=MAX_DB_ID),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ApiResponse[list[SpeedRankItem]]:
    get_visible_problem_or_404(db, user, problem_id)

    subs = db.scalars(
        select(Submission)
        .where(
            Submission.problem_id == problem_id,
            Submission.status == SubmissionStatus.AC,
            Submission.time_used_ms.is_not(None),
        )
        .order_by(Submission.time_used_ms.asc(), Submission.id.asc())
    ).all()

    best: dict[int, Submission] = {}
    for sub in subs:
        if sub.user_id in best:
            continue
        best[sub.user_id] = sub

    ordered = sorted(best.values(), key=lambda s: (s.time_used_ms or 0, s.id))
    return ApiResponse[list[SpeedRankItem]](
        data=[
            SpeedRankItem(
                rank=idx + 1,
                user_id=sub.user_id,
                username=sub.submitter.username,
                display_name=sub.submitter.display_name,
                time_used_ms=sub.time_used_ms or 0,
                memory_kb=sub.memory_kb,
                submission_id=sub.id,
                created_at=sub.created_at,
            )
            for idx, sub in enumerate(ordered[:limit])
        ]
    )


@router.get(
    "/{problem_id}",
    response_model=ApiResponse[ProblemDetail],
    summary="题目详情（不含隐藏测试）",
)
def get_problem(
    problem_id: int = Path(gt=0, le=MAX_DB_ID),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ApiResponse[ProblemDetail]:
    problem = get_visible_problem_or_404(db, user, problem_id)
    return ApiResponse[ProblemDetail](data=build_problem_detail(db, problem, user))


@router.patch(
    "/{problem_id}",
    response_model=ApiResponse[ProblemDetail],
    summary="编辑题目 / 上下架（出题人本人或管理员）",
)
def update_problem(
    payload: ProblemUpdate,
    problem_id: int = Path(gt=0, le=MAX_DB_ID),
    db: Session = Depends(get_db),
    user: User = Depends(require_teacher_or_admin),
) -> ApiResponse[ProblemDetail]:
    problem = db.get(Problem, problem_id)
    if problem is None:
        raise BizError(404, ErrorCode.NOT_FOUND, "题目不存在")
    if not can_manage_problem(user, problem):
        raise BizError(403, ErrorCode.FORBIDDEN, "只能修改自己出的题")

    if payload.title is not None:
        problem.title = payload.title.strip()
    if payload.statement is not None:
        problem.statement = payload.statement.strip()
    if payload.difficulty is not None:
        problem.difficulty = payload.difficulty
    if payload.tags is not None:
        problem.tags = [t.strip() for t in payload.tags if t.strip()]
    if payload.visibility is not None:
        problem.visibility = payload.visibility
    if payload.time_limit_ms is not None:
        problem.time_limit_ms = payload.time_limit_ms
    if payload.memory_limit_kb is not None:
        problem.memory_limit_kb = payload.memory_limit_kb

    # 样例 / 隐藏点：传了就整体替换，没传保持原样。case_no 重新连续编号。
    if payload.samples is not None or payload.hidden_test_cases is not None:
        db.query(TestCase).filter(TestCase.problem_id == problem.id).delete()
        db.flush()
        case_no = 1
        for sample in payload.samples or []:
            db.add(
                TestCase(
                    problem_id=problem.id,
                    case_no=case_no,
                    input_data=sample.input,
                    expected_output=sample.output,
                    is_hidden=False,
                    explanation=sample.explanation,
                )
            )
            case_no += 1
        for hidden in payload.hidden_test_cases or []:
            db.add(
                TestCase(
                    problem_id=problem.id,
                    case_no=case_no,
                    input_data=hidden.input,
                    expected_output=hidden.output,
                    is_hidden=True,
                )
            )
            case_no += 1

    db.commit()
    db.refresh(problem)
    return ApiResponse[ProblemDetail](data=build_problem_detail(db, problem, user))
