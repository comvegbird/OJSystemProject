"""管理员接口：用户管理、全站提交审计、排行榜。

第 1 周原本没有管理员专属能力（管理员和教师看到的一样），这里补上三块：
  · GET   /admin/users          用户列表（含提交数）
  · PATCH /admin/users/{id}     停用/启用账号、调整角色
  · GET   /admin/submissions    全站提交（含学生看不到的 errorMessage）
  · GET   /admin/rank           排行榜（按通过题数）

安全约定：
  · 全部要求 admin 角色；
  · 不能停用或降级自己（避免把自己锁在门外）；
  · 停用立即生效——deps.get_current_user 每次请求都会校验 status。
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..appmeta import get_super_admin_id, set_super_admin_id
from ..config import settings
from ..constants import MAX_DB_ID, MAX_PAGE, ErrorCode, Role, SubmissionStatus, UserStatus
from ..database import get_db
from ..deps import require_admin, require_teacher_or_admin
from ..errors import BizError
from ..models import Problem, Submission, User
from ..schemas import (
    AdminSubmissionDetail,
    AdminSubmissionItem,
    AdminUserItem,
    AdminUserPatch,
    ApiResponse,
    DeleteResult,
    Page,
    RankItem,
    SampleResult,
    TransferSuper,
    UserCreate,
)
from ..security import hash_password

router = APIRouter(prefix="/admin", tags=["管理员"])


@router.get(
    "/users",
    response_model=ApiResponse[Page[AdminUserItem]],
    summary="用户列表",
)
def list_users(
    page: int = Query(default=1, ge=1, le=MAX_PAGE),
    page_size: int = Query(
        default=settings.default_page_size, ge=1, le=settings.max_page_size, alias="pageSize"
    ),
    keyword: str | None = Query(default=None, max_length=64),
    role: str | None = Query(default=None, max_length=16),
    status: str | None = Query(default=None, max_length=16),
    db: Session = Depends(get_db),
    viewer: User = Depends(require_teacher_or_admin),
) -> ApiResponse[Page[AdminUserItem]]:
    stmt = select(User)

    # 教师也能看名单（用来建学生账号），但只能看到学生。
    if viewer.role == Role.TEACHER:
        stmt = stmt.where(User.role == Role.STUDENT)
    elif role:
        stmt = stmt.where(User.role == role)

    if keyword:
        pattern = f"%{keyword.strip()}%"
        stmt = stmt.where(or_(User.username.like(pattern), User.display_name.like(pattern)))
    if status:
        stmt = stmt.where(User.status == status)
    stmt = stmt.order_by(User.id.asc())

    users = list(db.scalars(stmt).all())
    total = len(users)

    counts = dict(
        db.execute(
            select(Submission.user_id, func.count(Submission.id)).group_by(Submission.user_id)
        ).all()
    )

    start = (page - 1) * page_size
    super_id = get_super_admin_id(db)
    items = [
        AdminUserItem(
            id=u.id,
            username=u.username,
            display_name=u.display_name,
            role=u.role,
            status=u.status,
            created_at=u.created_at,
            submission_count=int(counts.get(u.id, 0)),
            is_super=(u.id == super_id),
        )
        for u in users[start : start + page_size]
    ]
    return ApiResponse[Page[AdminUserItem]](
        data=Page[AdminUserItem](items=items, page=page, page_size=page_size, total=total)
    )


@router.post(
    "/users",
    response_model=ApiResponse[AdminUserItem],
    status_code=201,
    summary="新建成员（教师只能建学生，管理员可建任意角色）",
)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    viewer: User = Depends(require_teacher_or_admin),
) -> ApiResponse[AdminUserItem]:
    role = payload.role
    if viewer.role == Role.TEACHER and role != Role.STUDENT:
        raise BizError(403, ErrorCode.FORBIDDEN, "教师只能创建学生账号")

    exists = db.scalar(select(User).where(User.username == payload.username))
    if exists is not None:
        raise BizError(400, ErrorCode.INVALID_PARAM, "用户名已存在")

    user = User(
        username=payload.username.strip(),
        display_name=payload.display_name.strip(),
        password_hash=hash_password(payload.password),
        role=role,
        status=UserStatus.ACTIVE,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    return ApiResponse[AdminUserItem](
        data=AdminUserItem(
            id=user.id,
            username=user.username,
            display_name=user.display_name,
            role=user.role,
            status=user.status,
            created_at=user.created_at,
            submission_count=0,
        )
    )


@router.patch(
    "/users/{user_id}",
    response_model=ApiResponse[AdminUserItem],
    summary="停用/启用账号、调整角色",
)
def update_user(
    payload: AdminUserPatch,
    user_id: int = Path(gt=0, le=MAX_DB_ID),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
) -> ApiResponse[AdminUserItem]:
    target = db.get(User, user_id)
    if target is None:
        raise BizError(404, ErrorCode.NOT_FOUND, "用户不存在")
    # 系统管理员只能由它自己改（转让走 /admin/transfer-super）
    super_id = get_super_admin_id(db)
    if target.id == super_id and target.id != admin.id:
        raise BizError(403, ErrorCode.FORBIDDEN, "系统管理员账号不能被其他账号修改，只能由其本人主动转让")
    if target.id == admin.id:
        # 允许改自己的显示信息，但不允许停用或降级自己
        if payload.status == UserStatus.DISABLED:
            raise BizError(400, ErrorCode.INVALID_PARAM, "不能停用自己的账号")
        if payload.role is not None and payload.role != Role.ADMIN:
            raise BizError(400, ErrorCode.INVALID_PARAM, "不能降级自己的管理员角色")

    if payload.status is not None:
        target.status = payload.status
    if payload.role is not None:
        target.role = payload.role

    db.commit()
    db.refresh(target)

    count = db.scalar(
        select(func.count(Submission.id)).where(Submission.user_id == target.id)
    ) or 0
    return ApiResponse[AdminUserItem](
        data=AdminUserItem(
            id=target.id,
            username=target.username,
            display_name=target.display_name,
            role=target.role,
            status=target.status,
            created_at=target.created_at,
            submission_count=int(count),
            is_super=(target.id == super_id),
        )
    )


@router.delete(
    "/users/{user_id}",
    response_model=ApiResponse[DeleteResult],
    summary="删除账号（有提交记录时要带 force 二次确认）",
)
def delete_user(
    user_id: int = Path(gt=0, le=MAX_DB_ID),
    force: bool = Query(default=False, description="true 表示确认连同提交记录一起删除"),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
) -> ApiResponse[DeleteResult]:
    target = db.get(User, user_id)
    if target is None:
        raise BizError(404, ErrorCode.NOT_FOUND, "用户不存在")
    if target.id == admin.id:
        raise BizError(400, ErrorCode.INVALID_PARAM, "不能删除自己的账号")

    super_id = get_super_admin_id(db)
    if target.id == super_id:
        raise BizError(403, ErrorCode.FORBIDDEN, "系统管理员账号不能被删除，请先转让权限")

    submissions = int(
        db.scalar(select(func.count(Submission.id)).where(Submission.user_id == target.id)) or 0
    )
    if submissions and not force:
        raise BizError(
            400,
            ErrorCode.INVALID_PARAM,
            f"该账号有 {submissions} 条提交记录，确认后会一并删除；确认请带 force=true 重试",
        )

    if submissions:
        db.query(Submission).filter(Submission.user_id == target.id).delete()

    db.delete(target)
    db.commit()
    return ApiResponse[DeleteResult](
        data=DeleteResult(deleted_user_id=user_id, deleted_submissions=submissions)
    )


@router.post(
    "/transfer-super",
    response_model=ApiResponse[AdminUserItem],
    summary="转让系统管理员（仅当前系统管理员可用）",
)
def transfer_super(
    payload: TransferSuper,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
) -> ApiResponse[AdminUserItem]:
    super_id = get_super_admin_id(db)
    if admin.id != super_id:
        raise BizError(403, ErrorCode.FORBIDDEN, "只有系统管理员本人可以转让权限")

    target = db.get(User, payload.user_id)
    if target is None:
        raise BizError(404, ErrorCode.NOT_FOUND, "用户不存在")
    if target.id == admin.id:
        raise BizError(400, ErrorCode.INVALID_PARAM, "不能转让给自己")
    if target.role != Role.ADMIN:
        raise BizError(400, ErrorCode.INVALID_PARAM, "只能转给管理员角色的账号")

    set_super_admin_id(db, target.id)

    count = int(
        db.scalar(select(func.count(Submission.id)).where(Submission.user_id == target.id)) or 0
    )
    return ApiResponse[AdminUserItem](
        data=AdminUserItem(
            id=target.id,
            username=target.username,
            display_name=target.display_name,
            role=target.role,
            status=target.status,
            created_at=target.created_at,
            submission_count=count,
            is_super=True,
        )
    )


@router.get(
    "/submissions",
    response_model=ApiResponse[Page[AdminSubmissionItem]],
    summary="全站提交记录（教师可看全部，errorMessage 仅管理员）",
)
def list_all_submissions(
    page: int = Query(default=1, ge=1, le=MAX_PAGE),
    page_size: int = Query(
        default=settings.default_page_size, ge=1, le=settings.max_page_size, alias="pageSize"
    ),
    status: str | None = Query(default=None, max_length=32),
    problem_id: int | None = Query(default=None, gt=0, le=MAX_DB_ID, alias="problemId"),
    user_id: int | None = Query(default=None, gt=0, le=MAX_DB_ID, alias="userId"),
    keyword: str | None = Query(default=None, max_length=100),
    db: Session = Depends(get_db),
    viewer: User = Depends(require_teacher_or_admin),
) -> ApiResponse[Page[AdminSubmissionItem]]:
    stmt = select(Submission)
    if status:
        stmt = stmt.where(Submission.status == status)
    if problem_id is not None:
        stmt = stmt.where(Submission.problem_id == problem_id)
    if user_id is not None:
        stmt = stmt.where(Submission.user_id == user_id)

    rows = list(db.scalars(stmt.order_by(Submission.id.desc())).all())
    if keyword and keyword.strip():
        kw = keyword.strip().lower()
        rows = [
            s
            for s in rows
            if kw in (s.problem.title or "").lower()
            or kw in (s.submitter.username or "").lower()
            or kw in (s.submitter.display_name or "").lower()
        ]

    total = len(rows)
    start = (page - 1) * page_size
    show_error = viewer.role == Role.ADMIN

    items = [
        AdminSubmissionItem(
            id=s.id,
            user_id=s.user_id,
            username=s.submitter.username,
            display_name=s.submitter.display_name,
            problem_id=s.problem_id,
            problem_title=s.problem.title,
            language=s.language,
            status=s.status,
            time_used_ms=s.time_used_ms,
            memory_kb=s.memory_kb,
            error_message=s.error_message if show_error else None,
            created_at=s.created_at,
        )
        for s in rows[start : start + page_size]
    ]
    return ApiResponse[Page[AdminSubmissionItem]](
        data=Page[AdminSubmissionItem](items=items, page=page, page_size=page_size, total=total)
    )


@router.get(
    "/submissions/{submission_id}",
    response_model=ApiResponse[AdminSubmissionDetail],
    summary="提交记录详情（教师/管理员可看代码与逐样例结果）",
)
def admin_submission_detail(
    submission_id: int = Path(gt=0, le=MAX_DB_ID),
    db: Session = Depends(get_db),
    viewer: User = Depends(require_teacher_or_admin),
) -> ApiResponse[AdminSubmissionDetail]:
    sub = db.get(Submission, submission_id)
    if sub is None:
        raise BizError(404, ErrorCode.NOT_FOUND, "提交不存在")

    results = None
    if sub.sample_results:
        results = [SampleResult(**item) for item in sub.sample_results]
    passed = sum(1 for item in (sub.sample_results or []) if item.get("passed"))

    return ApiResponse[AdminSubmissionDetail](
        data=AdminSubmissionDetail(
            id=sub.id,
            user_id=sub.user_id,
            username=sub.submitter.username,
            display_name=sub.submitter.display_name,
            problem_id=sub.problem_id,
            problem_title=sub.problem.title,
            language=sub.language,
            code=sub.code,
            status=sub.status,
            time_used_ms=sub.time_used_ms,
            memory_kb=sub.memory_kb,
            sample_passed=passed if sub.sample_results is not None else None,
            sample_total=len([c for c in sub.problem.test_cases if not c.is_hidden]),
            sample_results=results,
            error_message=sub.error_message if viewer.role == Role.ADMIN else None,
            created_at=sub.created_at,
            finished_at=sub.finished_at,
        )
    )


@router.get(
    "/rank",
    response_model=ApiResponse[list[RankItem]],
    summary="排行榜（按通过题数）",
)
def rank(
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> ApiResponse[list[RankItem]]:
    return ApiResponse[list[RankItem]](data=build_rank(db, limit))


def build_rank(db: Session, limit: int = 50) -> list[RankItem]:
    """通过题数 = 该用户 AC 过的不同题目数；并列时提交少的排前面。"""
    base = db.execute(
        select(
            User.id,
            User.username,
            User.display_name,
            func.count(Submission.id).label("total"),
        )
        .join(Submission, Submission.user_id == User.id)
        .where(User.role == Role.STUDENT)
        .group_by(User.id, User.username, User.display_name)
    ).all()

    solved = dict(
        db.execute(
            select(Submission.user_id, func.count(func.distinct(Submission.problem_id)))
            .where(Submission.status == SubmissionStatus.AC)
            .group_by(Submission.user_id)
        ).all()
    )
    accepted = dict(
        db.execute(
            select(Submission.user_id, func.count(Submission.id))
            .where(Submission.status == SubmissionStatus.AC)
            .group_by(Submission.user_id)
        ).all()
    )

    board = [
        (uid, uname, dname, int(solved.get(uid, 0)), int(total), int(accepted.get(uid, 0)))
        for uid, uname, dname, total in base
    ]
    board.sort(key=lambda x: (-x[3], x[4], x[0]))

    return [
        RankItem(
            rank=idx + 1,
            user_id=uid,
            username=uname,
            display_name=dname,
            solved=solved_n,
            submissions=total,
            accepted=ac_n,
        )
        for idx, (uid, uname, dname, solved_n, total, ac_n) in enumerate(board[:limit])
    ]
