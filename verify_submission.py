"""Read-only preflight for the Hack4Biz source checkout and original SQLite file."""
import argparse
import hashlib
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def check_data(path):
    expected, name = (ROOT / "data/SHA256SUMS").read_text(encoding="utf-8").split()
    if name != "working_capital.sqlite":
        raise ValueError("Kiểm tra lại tên tệp trong data/SHA256SUMS.")
    if not path.is_file():
        raise ValueError("Thiếu working_capital.sqlite. Xem data/README.md hoặc đặt VK_DATA.")
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != expected:
        raise ValueError(f"Sai dữ liệu gốc. SHA-256 đọc được là {actual}.")
    return actual


def git(*args):
    result = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=True)
    return result.stdout.decode("utf-8").strip()


def private_file(name):
    path = Path(name.lower())
    return (
        any(p in {".private", "pgdata", "vonkip-private", "practice_set",
                  "ai-working-capital-financing"} for p in path.parts)
        or path.match("practice_t1_*.csv") or path.match("*dataset*.zip")
        or path.match("data/*.csv") or path.match("data/manifest.json")
        or path.name in {".env", ".workspace-local", "tai-khoan-demo.txt", "postgres.json", ".pgpass"}
        or (path.name.startswith(".env.") and path.name != ".env.example")
        or ".sqlite" in path.name or ".db-" in path.name
        or path.suffix in {".db", ".log", ".pem", ".key", ".pfx", ".p12"}
    )


def check_checkout(expected):
    if git("rev-parse", "--verify", "HEAD") != expected.lower():
        raise ValueError("HEAD không khớp mã commit đầy đủ đã nộp.")
    if git("status", "--porcelain", "--untracked-files=all"):
        raise ValueError("Bản làm việc còn thay đổi. Hãy kiểm tra trên bản lấy riêng từ commit.")
    paths = git("ls-tree", "--full-tree", "-r", "-z", "--name-only", "HEAD").split("\0")
    if any(private_file(name) for name in paths):
        raise ValueError("Commit chứa dữ liệu gốc, tập luyện tập hoặc tệp riêng. Kiểm tra trước khi chia sẻ.")
    git("ls-files", "--error-unmatch", "app.py", "run.py", "static/index.html",
        "requirements.txt", "README.md", "data/README.md", "data/SHA256SUMS",
        "verify_submission.py", "setup_local.py", "scripts/reproduce.py", "scripts/reproduce_capacity.py",
        "agents/workflow.py", "chat/desk.py", "intake/interview.py", "finance/engine.py",
        "database/store.py", "radar/monitor.py", "tests/test_core.py", "tests/test_practice.py")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", help="Mã commit đầy đủ ghi trong phiếu nộp")
    args = parser.parse_args()
    try:
        if args.commit is not None:
            check_checkout(args.commit)
            print("Commit", args.commit)
        path = Path(os.environ.get("VK_DATA", ROOT / "data/working_capital.sqlite"))
        print("SHA-256 working_capital.sqlite", check_data(path))
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Không thể xác nhận bản nộp. {exc}\n")


if __name__ == "__main__":
    main()
