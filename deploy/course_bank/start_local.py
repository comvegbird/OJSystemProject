"""Start local Compose, import the course bank and check student visibility."""
import os
from pathlib import Path
import subprocess
import webbrowser

from bootstrap import Api, import_bank, login, pages
from generate import build

BASE = "http://127.0.0.1:8080"


def main():
    root = Path(__file__).resolve().parents[2]
    subprocess.run(["docker", "compose", "up", "-d", "--build", "--wait"], cwd=root, check=True)
    print("Ready", Api(BASE).call("/health/ready"))
    teacher, owner = login(BASE, "teacher1", os.getenv("OJ_TEACHER_PASSWORD", "123456"))
    admin, manager = login(BASE, "admin", os.getenv("OJ_ADMIN_PASSWORD", "123456"))
    student, user = login(BASE, "student1", os.getenv("OJ_STUDENT_PASSWORD", "123456"))
    if (owner["role"], manager["role"], user["role"]) != ("TEACHER", "ADMIN", "STUDENT"):
        raise RuntimeError("Unexpected local account roles")
    bank = build()
    ids = import_bank(teacher, admin, owner["id"], bank)
    visible = {p["id"] for p in pages(student, "/problems")}
    missing = set(ids.values()) - visible
    print(f"student1 sees {len(visible)} problems, including {len(ids)-len(missing)}/{len(bank)} course problems")
    if missing:
        raise RuntimeError(f"Missing course IDs: {sorted(missing)}")
    print(BASE + "/ui/")
    webbrowser.open(BASE + "/ui/")


if __name__ == "__main__":
    main()
