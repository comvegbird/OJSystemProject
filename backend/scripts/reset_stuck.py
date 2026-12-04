"""把卡住的提交重新排队。

什么时候用：
  · 「我的提交」里有一条永远停在**运行中**——它被某个判题进程领走了（claim 会把状态改成
    RUNNING），但那个进程没回报就退出了（崩了、Ctrl+C、或者跑了冒烟脚本）。
  · claim 接口只领 QUEUED，所以这种孤儿提交不会再被处理，只能手工踢回队列。

用法：
    python scripts/reset_stuck.py --dry-run   # 只看有哪些卡住，不改
    python scripts/reset_stuck.py             # 把 RUNNING 全部踢回 QUEUED
    python scripts/reset_stuck.py --all       # 连 QUEUED 也一起（一般不需要）

踢回之后，判题器（mock_judge.py）下一轮就会重新领到并给出结果。
"""

from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path

DEFAULT_DB = Path(__file__).resolve().parents[1] / "oj.db"


def main() -> int:
    parser = argparse.ArgumentParser(description="把卡住的提交重新排队")
    parser.add_argument("--db", default=str(DEFAULT_DB), help="SQLite 文件路径")
    parser.add_argument("--dry-run", action="store_true", help="只列出，不修改")
    parser.add_argument("--all", action="store_true", help="连 QUEUED 一起重置")
    args = parser.parse_args()

    db = Path(args.db)
    if not db.is_file():
        print(f"找不到数据库：{db}")
        print("请确认在 backend 目录、并且已经跑过 python -m app.seed --reset")
        return 1

    states = ("QUEUED", "RUNNING") if args.all else ("RUNNING",)
    placeholders = ",".join("?" for _ in states)

    conn = sqlite3.connect(str(db))
    try:
        rows = conn.execute(
            f"SELECT id, status, problem_id, created_at FROM submission "
            f"WHERE status IN ({placeholders}) ORDER BY id",
            states,
        ).fetchall()

        if not rows:
            print("没有卡住的提交，队列是干净的。")
            return 0

        print(f"发现 {len(rows)} 条需要处理：")
        for sid, status, pid, created in rows:
            print(f"  #{sid}  {status:8s}  题目 #{pid}  {created}")

        if args.dry_run:
            print("\n（--dry-run，未修改）")
            return 0

        conn.execute(
            f"UPDATE submission SET status='QUEUED', started_at=NULL "
            f"WHERE status IN ({placeholders})",
            states,
        )
        conn.commit()
        print(f"\n已把 {len(rows)} 条踢回 QUEUED，判题器下一轮会重新处理。")
        print("如果判题器还没开：python scripts/mock_judge.py")
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
