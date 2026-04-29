from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _get_int_env(name: str, default: int | None = None) -> int | None:
    raw_value = os.getenv(name, "")
    if not raw_value:
        return default
    try:
        return int(raw_value)
    except ValueError:
        return default


def _get_channel_chat_id() -> int | str | None:
    raw_channel_id = os.getenv("CHANNEL_ID", "").strip()
    channel_link = os.getenv("CHANNEL_LINK", "").strip()

    if raw_channel_id:
        try:
            return int(raw_channel_id)
        except ValueError:
            return raw_channel_id

    if channel_link.startswith("https://t.me/"):
        username = channel_link.removeprefix("https://t.me/").strip("/").split("/")[0]
        if username:
            return f"@{username}"

    return None


BOT_TOKEN = os.getenv("BOT_TOKEN", "PASTE_BOT_TOKEN_HERE")
ADMIN_ID = _get_int_env("ADMIN_ID")
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "").strip().lstrip("@").lower() or None
CHANNEL_ID = _get_channel_chat_id()
CHANNEL_LINK = os.getenv("CHANNEL_LINK", "https://t.me/your_channel")

DATABASE_PATH = BASE_DIR / "database.sqlite3"
TIMEZONE = os.getenv("TIMEZONE", "Europe/Moscow")

# Базовые настройки для генерации слотов на панели администратора.
WORK_START_HOUR = int(os.getenv("WORK_START_HOUR", "9"))
WORK_END_HOUR = int(os.getenv("WORK_END_HOUR", "20"))
SLOT_INTERVAL_MINUTES = int(os.getenv("SLOT_INTERVAL_MINUTES", "60"))

MONTH_AHEAD_DAYS = 31
