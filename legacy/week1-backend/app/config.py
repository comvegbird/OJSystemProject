"""运行配置。全部可通过环境变量覆盖，便于 F 部署时外置。"""

from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _int_env(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw)
    except ValueError:
        return default


class Settings:
    """第 1 周所需配置。新增配置项时同步更新 README 与 docs/权限与状态约定。"""

    def __init__(self) -> None:
        self.app_name = "OJ 在线评测系统 API（C · 第 1 周）"
        self.app_version = "0.1.0"
        self.database_url = os.getenv(
            "DATABASE_URL", f"sqlite:///{(BASE_DIR / 'oj.db').as_posix()}"
        )
        self.jwt_secret = os.getenv(
            "JWT_SECRET", "oj-dev-secret-change-me-please-32-bytes-min"
        )
        self.jwt_algorithm = "HS256"
        self.access_token_minutes = _int_env("ACCESS_TOKEN_MINUTES", 480)
        # 与 E 约定的内部服务令牌；部署时必须改掉默认值。
        self.judge_service_token = os.getenv("JUDGE_SERVICE_TOKEN", "oj-dev-judge-token")
        # 首版只支持一门课程语言。
        self.course_language = os.getenv("COURSE_LANGUAGE", "python").strip().lower()
        self.max_code_bytes = _int_env("MAX_CODE_BYTES", 64 * 1024)
        # PBKDF2 迭代次数；测试环境可调低加速，生产保持默认。
        self.password_hash_iterations = _int_env("PASSWORD_HASH_ITERATIONS", 120_000)
        self.default_page_size = 20
        self.max_page_size = 100
        self.cors_origins = [
            origin.strip()
            for origin in os.getenv("CORS_ORIGINS", "*").split(",")
            if origin.strip()
        ]


settings = Settings()
