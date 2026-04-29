from __future__ import annotations

from typing import TYPE_CHECKING

from config import ADMIN_ID, ADMIN_USERNAME

if TYPE_CHECKING:
    from database import Database


def normalize_username(username: str | None) -> str | None:
    if not username:
        return None
    return username.strip().lstrip("@").lower() or None


def bind_admin_if_matches(db: Database, user_id: int, username: str | None) -> bool:
    normalized = normalize_username(username)
    if not ADMIN_USERNAME or normalized != ADMIN_USERNAME:
        return False

    stored_admin_id = db.get_setting_int("admin_id")
    if stored_admin_id != user_id:
        db.set_setting("admin_id", str(user_id))
    return True


def get_admin_chat_id(db: Database) -> int | None:
    stored_admin_id = db.get_setting_int("admin_id")
    return stored_admin_id or ADMIN_ID


def is_admin_user(db: Database, user_id: int, username: str | None) -> bool:
    admin_chat_id = get_admin_chat_id(db)
    if admin_chat_id is not None and user_id == admin_chat_id:
        return True

    normalized = normalize_username(username)
    return ADMIN_USERNAME is not None and normalized == ADMIN_USERNAME
