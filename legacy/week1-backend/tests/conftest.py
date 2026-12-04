"""测试夹具：独立临时数据库 + 每个用例重建种子数据。

三个要点：
  1. 环境变量必须在 `import app.*` **之前**设置——`app/config.py` 在导入时就把配置读进对象了，
     之后再改 os.environ 不生效；
  2. 用临时目录下的 SQLite，绝不碰开发库 `oj.db`；
  3. 每个用例都 drop_all + create_all + 重新播种，用例之间互不影响，也不依赖执行顺序。
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest

_TEST_DIR = Path(tempfile.mkdtemp(prefix="oj-api-test-"))
os.environ["DATABASE_URL"] = f"sqlite:///{(_TEST_DIR / 'test.db').as_posix()}"
os.environ["JWT_SECRET"] = "test-secret-key-for-pytest-only-32bytes"
os.environ["JUDGE_SERVICE_TOKEN"] = "test-judge-token"
os.environ["ACCESS_TOKEN_MINUTES"] = "60"
os.environ["COURSE_LANGUAGE"] = "python"
# 测试里把 PBKDF2 迭代次数调低：默认值下登录一次要几十毫秒，19 个用例会明显变慢。
os.environ["PASSWORD_HASH_ITERATIONS"] = "1000"

from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import seed_database  # noqa: E402

JUDGE_HEADERS = {"X-Judge-Token": "test-judge-token"}


@pytest.fixture()
def client():
    """每个用例一个干净的库：先清空、再建表、再灌种子数据。"""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    seed_database()
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def auth_headers(client):
    """返回一个“登录函数”，用例按角色取令牌：auth_headers("teacher1")。"""

    def _login(username: str, password: str = "123456") -> dict[str, str]:
        response = client.post(
            "/auth/login", json={"username": username, "password": password}
        )
        assert response.status_code == 200, response.text
        token = response.json()["data"]["token"]
        return {"Authorization": f"Bearer {token}"}

    return _login
