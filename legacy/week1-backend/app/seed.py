"""开发/演示种子数据。运行：python -m app.seed [--reset]

--reset 会删除并重建全部表，只用于本地开发，生产环境禁止使用。
"""

from __future__ import annotations

import argparse

from sqlalchemy import select

from .constants import Role, UserStatus, Visibility
from .database import Base, SessionLocal, engine, init_db
from .models import Problem, TestCase, User
from .security import hash_password

DEFAULT_PASSWORD = "123456"

ACCOUNTS = [
    {
        "username": "student1",
        "display_name": "小林",
        "role": Role.STUDENT,
        "password": DEFAULT_PASSWORD,
    },
    {
        "username": "student2",
        "display_name": "小周",
        "role": Role.STUDENT,
        "password": DEFAULT_PASSWORD,
    },
    {
        "username": "teacher1",
        "display_name": "李老师",
        "role": Role.TEACHER,
        "password": DEFAULT_PASSWORD,
    },
    {
        "username": "admin",
        "display_name": "系统管理员",
        "role": Role.ADMIN,
        "password": DEFAULT_PASSWORD,
    },
]

PROBLEMS = [
    {
        "title": "A + B 问题",
        "statement": "输入两个整数 a 和 b，输出它们的和。",
        "difficulty": 1,
        "tags": ["入门", "数学"],
        "samples": [
            {"input": "1 2\n", "output": "3\n", "explanation": "1 + 2 = 3"},
            {"input": "10 20\n", "output": "30\n"},
        ],
        "hidden": [
            {"input": "0 0\n", "output": "0\n"},
            {"input": "-5 5\n", "output": "0\n"},
            {"input": "1000000000 1000000000\n", "output": "2000000000\n"},
        ],
    },
    {
        "title": "数组求和",
        "statement": "第一行输入整数 n（1 ≤ n ≤ 1000），第二行输入 n 个整数，输出它们的和。",
        "difficulty": 2,
        "tags": ["数组", "循环"],
        "samples": [
            {"input": "3\n1 2 3\n", "output": "6\n"},
        ],
        "hidden": [
            {"input": "1\n5\n", "output": "5\n"},
            {"input": "4\n-1 0 1 2\n", "output": "2\n"},
        ],
    },
]


def _create_problem(db, data: dict, teacher_id: int) -> Problem:
    problem = Problem(
        title=data["title"],
        statement=data["statement"],
        difficulty=data["difficulty"],
        tags=list(data["tags"]),
        visibility=Visibility.PUBLIC,
        time_limit_ms=1000,
        memory_limit_kb=65536,
        created_by=teacher_id,
    )
    case_no = 1
    for sample in data["samples"]:
        problem.test_cases.append(
            TestCase(
                case_no=case_no,
                input_data=sample["input"],
                expected_output=sample["output"],
                is_hidden=False,
                explanation=sample.get("explanation"),
            )
        )
        case_no += 1
    for hidden in data["hidden"]:
        problem.test_cases.append(
            TestCase(
                case_no=case_no,
                input_data=hidden["input"],
                expected_output=hidden["output"],
                is_hidden=True,
            )
        )
        case_no += 1
    db.add(problem)
    return problem


def seed_database(reset: bool = False) -> None:
    if reset:
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
    else:
        init_db()

    with SessionLocal() as db:
        users: dict[str, User] = {}
        for account in ACCOUNTS:
            user = db.scalar(select(User).where(User.username == account["username"]))
            if user is None:
                user = User(
                    username=account["username"],
                    password_hash=hash_password(account["password"]),
                    display_name=account["display_name"],
                    role=account["role"],
                    status=UserStatus.ACTIVE,
                )
                db.add(user)
                db.flush()
            users[account["username"]] = user

        teacher = users["teacher1"]
        for data in PROBLEMS:
            exists = db.scalar(select(Problem).where(Problem.title == data["title"]))
            if exists is None:
                _create_problem(db, data, teacher.id)

        db.commit()

    print("种子数据就绪。开发账号（密码均为 123456）：")
    for account in ACCOUNTS:
        print(f"  {account['role']:<8} {account['username']:<10} {account['display_name']}")


def main() -> None:
    parser = argparse.ArgumentParser(description="初始化 OJ 开发数据")
    parser.add_argument("--reset", action="store_true", help="删除并重建全部表（仅本地开发）")
    args = parser.parse_args()
    seed_database(reset=args.reset)


if __name__ == "__main__":
    main()
