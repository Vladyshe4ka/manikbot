from __future__ import annotations

from aiogram import Bot


async def get_subscription_status(bot: Bot, user_id: int) -> tuple[bool, str | None]:
    return True, None
