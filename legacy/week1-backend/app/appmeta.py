"""系统级配置：谁是「系统管理员」（超级管理员）。

规则（产品口径）：
  · 初始的系统管理员就是种子里的 admin 账号；
  · 它不能被任何其他账号停用、降级、删除；
  · 只有它自己可以把权力**转让**给另一位管理员，转让后自己变成普通管理员。

实现上放在 app_setting 表里存一个 id，首次用到时按用户名 admin 兜底并落库，
这样老数据库升级上来也不用手工迁移。
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import AppSetting, User

KEY = "super_admin_id"


def get_super_admin_id(db: Session) -> int | None:
    row = db.get(AppSetting, KEY)
    if row is not None:
        try:
            return int(row.value)
        except (TypeError, ValueError):
            pass

    fallback = db.scalar(select(User).where(User.username == "admin"))
    if fallback is None:
        return None
    _write(db, fallback.id)
    return fallback.id


def set_super_admin_id(db: Session, user_id: int) -> None:
    _write(db, user_id)


def _write(db: Session, user_id: int) -> None:
    row = db.get(AppSetting, KEY)
    if row is None:
        db.add(AppSetting(key=KEY, value=str(user_id)))
    else:
        row.value = str(user_id)
    db.commit()
