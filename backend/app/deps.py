"""公共依赖：登录用户、角色校验、内部判题令牌。第 2 周起班级归属校验也放这里复用。"""

from __future__ import annotations

import hmac
from collections.abc import Callable

import jwt
from fastapi import Depends, Header
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .config import settings
from .constants import MAX_DB_ID, ErrorCode, Role, UserStatus
from .database import get_db
from .errors import BizError
from .models import User
from .security import decode_access_token

_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or not credentials.credentials:
        raise BizError(401, ErrorCode.UNAUTHENTICATED, "未登录或登录已过期")
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload.get("sub", ""))
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise BizError(401, ErrorCode.UNAUTHENTICATED, "未登录或登录已过期") from None
    if user_id < 1 or user_id > MAX_DB_ID:
        raise BizError(401, ErrorCode.UNAUTHENTICATED, "未登录或登录已过期")

    user = db.get(User, user_id)
    if user is None:
        raise BizError(401, ErrorCode.UNAUTHENTICATED, "未登录或登录已过期")
    if user.status != UserStatus.ACTIVE:
        # 停用后即使 token 未过期也立即拒绝（第 4 周验收项，本周先按此实现）。
        raise BizError(403, ErrorCode.ACCOUNT_DISABLED, "账号已停用")
    return user


def require_roles(*roles: str) -> Callable[[User], User]:
    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise BizError(403, ErrorCode.FORBIDDEN, "无权执行该操作")
        return user

    return dependency


require_student = require_roles(Role.STUDENT)
require_teacher_or_admin = require_roles(Role.TEACHER, Role.ADMIN)
require_admin = require_roles(Role.ADMIN)


def verify_judge_token(
    x_judge_token: str | None = Header(default=None, alias="X-Judge-Token"),
) -> None:
    # 按字节比较：HTTP 头可能被解码出非 ASCII 字符，hmac.compare_digest 对
    # 非 ASCII str 会抛 TypeError，不能让它变成 500。
    provided = (x_judge_token or "").encode("utf-8", errors="ignore")
    expected = settings.judge_service_token.encode("utf-8")
    if not provided or not hmac.compare_digest(provided, expected):
        raise BizError(401, ErrorCode.BAD_JUDGE_TOKEN, "判题服务令牌无效")
