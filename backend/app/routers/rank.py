"""排行榜：所有登录用户都能看（不限于管理员）。

数据口径见 routers/admin.build_rank：按「AC 过的不同题目数」降序，并列时提交少的靠前。
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import User
from ..schemas import ApiResponse, RankItem
from .admin import build_rank

router = APIRouter(tags=["排行榜"])


@router.get(
    "/rank",
    response_model=ApiResponse[list[RankItem]],
    summary="排行榜",
)
def get_rank(
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> ApiResponse[list[RankItem]]:
    return ApiResponse[list[RankItem]](data=build_rank(db, limit))
