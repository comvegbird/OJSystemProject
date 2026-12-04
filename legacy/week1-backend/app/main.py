"""应用入口。启动：uvicorn app.main:app --reload"""

from __future__ import annotations

import logging
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from .config import settings
from .constants import ErrorCode
from .database import init_db
from .errors import BizError, envelope
from .routers import admin, auth, internal, problems, rank, submissions

logger = logging.getLogger("oj.api")

_STATUS_CODE_MAP = {
    400: ErrorCode.INVALID_PARAM,
    401: ErrorCode.UNAUTHENTICATED,
    403: ErrorCode.FORBIDDEN,
    404: ErrorCode.NOT_FOUND,
    405: ErrorCode.INVALID_PARAM,
    422: ErrorCode.INVALID_PARAM,
}
_STATUS_MESSAGE = {
    400: "请求参数错误",
    401: "未登录或登录已过期",
    403: "无权限",
    404: "资源不存在",
    405: "请求方法不允许",
    422: "请求参数错误",
}


def create_app() -> FastAPI:
    init_db()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "C 负责的 API 与业务服务，第 1 周范围：登录鉴权、录题、提交与结果查询、"
            "E 的评测结果回报。对外 JSON 使用 camelCase；成功 code=0，失败 HTTP 4xx/5xx + 细分 code。"
        ),
        docs_url="/docs",
        redoc_url=None,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(auth.router)
    app.include_router(problems.router)
    app.include_router(submissions.router)
    app.include_router(internal.router)
    app.include_router(rank.router)
    app.include_router(admin.router)

    # 前端静态页：仓库根的 frontend/ 挂到 /ui/，根路径直接跳过去。
    # 用 __file__ 解析，启动时不管在哪个目录都不会找不到。
    static_dir = Path(__file__).resolve().parents[2] / "frontend"
    if static_dir.is_dir():
        app.mount("/ui", StaticFiles(directory=str(static_dir), html=True), name="ui")

        @app.get("/", include_in_schema=False)
        async def _root() -> RedirectResponse:
            return RedirectResponse(url="/ui/")

        @app.get("/health", include_in_schema=False)
        async def _health() -> JSONResponse:
            return JSONResponse(
                {"status": "ok", "app": settings.app_name, "version": settings.app_version}
            )

    @app.exception_handler(BizError)
    async def _handle_biz_error(_request: Request, exc: BizError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=envelope(exc.data, exc.message, exc.code),
        )

    @app.exception_handler(RequestValidationError)
    async def _handle_validation_error(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        errors = exc.errors()
        message = "参数错误"
        if errors:
            first = errors[0]
            location = ".".join(
                str(part)
                for part in first.get("loc", ())
                if part not in ("body", "query", "path")
            )
            reason = first.get("msg", "格式不合法")
            message = f"参数错误：{location} {reason}".strip()
        return JSONResponse(
            status_code=400,
            content=envelope(None, message, ErrorCode.INVALID_PARAM),
        )

    @app.exception_handler(StarletteHTTPException)
    async def _handle_http_error(
        _request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        status_code = exc.status_code
        return JSONResponse(
            status_code=status_code,
            content=envelope(
                None,
                _STATUS_MESSAGE.get(status_code, str(exc.detail)),
                _STATUS_CODE_MAP.get(status_code, ErrorCode.INVALID_PARAM),
            ),
        )

    @app.exception_handler(Exception)
    async def _handle_unexpected(_request: Request, exc: Exception) -> JSONResponse:
        # 默认日志只记异常类型，避免 SQL 参数/响应内容里的隐藏测试或密码进入日志；
        # 需要堆栈时把日志级别调到 DEBUG。
        logger.error("unexpected error: %s", type(exc).__name__)
        logger.debug("unexpected error detail", exc_info=True)
        return JSONResponse(
            status_code=500,
            content=envelope(None, "服务内部错误", ErrorCode.INTERNAL_ERROR),
        )

    return app


app = create_app()
