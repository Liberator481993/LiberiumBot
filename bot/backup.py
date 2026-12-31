from __future__ import annotations

import os
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path


def create_backup(source: Path, destination_dir: Path, keep: int = 14) -> Path:
    if keep < 1:
        raise ValueError("BACKUP_KEEP must be at least 1.")
    if not source.is_file():
        raise FileNotFoundError(f"SQLite database not found: {source}")

    destination_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    destination = destination_dir / f"liberium-{stamp}-{datetime.now(timezone.utc).microsecond:06d}.sqlite3"

    previous_umask = os.umask(0o077)
    try:
        with sqlite3.connect(source, timeout=30) as src:
            with sqlite3.connect(destination, timeout=30) as dst:
                src.backup(dst)
                result = dst.execute("PRAGMA integrity_check").fetchone()
                if not result or str(result[0]).lower() != "ok":
                    raise RuntimeError("Backup integrity verification failed.")

        backups = sorted(
            destination_dir.glob("liberium-*.sqlite3"),
            key=lambda item: item.stat().st_mtime,
            reverse=True,
        )
        for old_backup in backups[keep:]:
            old_backup.unlink(missing_ok=True)
        return destination
    except Exception:
        destination.unlink(missing_ok=True)
        raise
    finally:
        os.umask(previous_umask)


def main() -> int:
    source = Path(os.getenv("DATABASE_PATH", "data/liberium.sqlite3"))
    destination_dir = Path(os.getenv("BACKUP_DIR", "backups"))
    try:
        keep = int(os.getenv("BACKUP_KEEP", "14"))
        path = create_backup(source, destination_dir, keep)
    except Exception as exc:
        print(f"Backup failed: {exc}", file=sys.stderr)
        return 1

    print(f"Verified SQLite backup created: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
