from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True, slots=True)
class Settings:
    bot_token: str
    admin_ids: frozenset[int]
    channel_id: str
    channel_url: str
    database_path: Path
    heartbeat_path: Path
    log_level: str


def load_settings() -> Settings:
    load_dotenv()
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError("BOT_TOKEN is missing. Set it in the server-side .env file.")

    admin_ids: set[int] = set()
    for value in os.getenv("ADMIN_IDS", "").split(","):
        value = value.strip()
        if not value:
            continue
        try:
            admin_ids.add(int(value))
        except ValueError as exc:
            raise RuntimeError(
                "ADMIN_IDS must contain comma-separated numeric Telegram user IDs."
            ) from exc
    if not admin_ids:
        raise RuntimeError("ADMIN_IDS is empty. Configure at least one numeric admin ID.")

    channel_id = os.getenv("CHANNEL_ID", "@mm2hubscripts").strip()
    channel_url = os.getenv("CHANNEL_URL", "https://t.me/mm2hubscripts").strip()
    if not channel_id:
        raise RuntimeError("CHANNEL_ID is empty.")
    if not channel_url.startswith(("https://", "http://")):
        raise RuntimeError("CHANNEL_URL must be an http:// or https:// URL.")

    database_path = Path(os.getenv("DATABASE_PATH", "data/liberium.sqlite3")).expanduser()
    heartbeat_path = Path(
        os.getenv("HEARTBEAT_PATH", "/tmp/liberium-bot.heartbeat")
    ).expanduser()
    log_level = os.getenv("LOG_LEVEL", "INFO").strip().upper()
    if log_level not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
        raise RuntimeError("LOG_LEVEL must be DEBUG, INFO, WARNING, ERROR or CRITICAL.")

    return Settings(
        bot_token=token,
        admin_ids=frozenset(admin_ids),
        channel_id=channel_id,
        channel_url=channel_url,
        database_path=database_path,
        heartbeat_path=heartbeat_path,
        log_level=log_level,
    )
