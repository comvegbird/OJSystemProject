"""认证接口：登录与当前用户。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..constants import ErrorCode, UserStatus
from ..database import get_db
from ..deps import get_current_user
from ..errors import BizError
from ..models import User
from ..schemas import ApiResponse, LoginData, LoginRequest, UserOut
from ..security import create_access_token, verify_password

router = APIRouter(tags=["认证"])


@router.post("/auth/login", response_model=ApiResponse[LoginData], summary="登录")
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> ApiResponse[LoginData]:
    user = db.scalar(select(User).where(User.username == payload.username.strip()))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise BizError(401, ErrorCode.BAD_CREDENTIALS, "用户名或密码错误")
    if user.status != UserStatus.ACTIVE:
        raise BizError(403, ErrorCode.ACCOUNT_DISABLED, "账号已停用")

    token, expires_in = create_access_token(user.id, user.role)
    data = LoginData(
        token=token,
        expires_in=expires_in,
        user=UserOut.model_validate(user),
    )
    return ApiResponse[LoginData](data=data)


@router.get("/me", response_model=ApiResponse[UserOut], summary="当前用户信息")
def me(user: User = Depends(get_current_user)) -> ApiResponse[UserOut]:
    return ApiResponse[UserOut](data=UserOut.model_validate(user))
