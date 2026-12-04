"""业务异常与统一响应信封。

约定（第 1 周起四周不变）：
    { "code": 0, "message": "ok", "data": ... }
错误时 HTTP 状态码表达大类，code 表达细分原因，data 为 null。
"""

from __future__ import annotations

from typing import Any


class BizError(Exception):
    def __init__(self, status_code: int, code: int, message: str, data: Any = None) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.data = data


def envelope(data: Any = None, message: str = "ok", code: int = 0) -> dict[str, Any]:
    return {"code": code, "message": message, "data": data}
