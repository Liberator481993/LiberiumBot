from __future__ import annotations

import os
import sqlite3
import sys
import time
from pathlib import Path


def main() -> int:
    heartbeat = Path(os.getenv("HEARTBEAT_PATH", "/tmp/liberium-bot.heartbeat"))
    database = Path(os.getenv("DATABASE_PATH", "data/liberium.sqlite3"))

    try:
        timestamp = float(heartbeat.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        print("Bot heartbeat is missing or unreadable.", file=sys.stderr)
        return 1

    max_age = float(os.getenv("HEARTBEAT_MAX_AGE_SECONDS", "90"))
    if time.time() - timestamp > max_age:
        print("Bot event loop heartbeat is stale.", file=sys.stderr)
        return 1

    if not database.is_file():
        print("SQLite database does not exist.", file=sys.stderr)
        return 1

    try:
        with sqlite3.connect(database, timeout=5) as db:
            row = db.execute("PRAGMA quick_check").fetchone()
        if not row or str(row[0]).lower() != "ok":
            print("SQLite quick_check failed.", file=sys.stderr)
            return 1
    except sqlite3.Error as exc:
        print(f"SQLite health check failed: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
