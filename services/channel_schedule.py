from __future__ import annotations

from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError

from config import CHANNEL_ID
from database import Database
from utils.formatters import format_channel_schedule


async def publish_schedule_for_date(bot: Bot, db: Database, work_date: str) -> None:
    if not CHANNEL_ID:
        return

    day_record = db.get_day_record(work_date)
    slots = db.get_slots_for_date(work_date)
    is_closed = bool(day_record["is_closed"]) if day_record else False
    text = format_channel_schedule(work_date=work_date, is_closed=is_closed, slots=slots)

    message_id = db.get_schedule_post(work_date)
    if message_id:
        try:
            await bot.edit_message_text(
                chat_id=CHANNEL_ID,
                message_id=message_id,
                text=text,
            )
            return
        except TelegramBadRequest as error:
            if "message is not modified" in str(error).lower():
                return
            db.delete_schedule_post(work_date)

    try:
        message = await bot.send_message(chat_id=CHANNEL_ID, text=text)
    except TelegramForbiddenError:
        return

    db.save_schedule_post(work_date, message.message_id)
