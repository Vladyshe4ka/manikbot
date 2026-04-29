from __future__ import annotations

import asyncio
import logging
from zoneinfo import ZoneInfo

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from config import BOT_TOKEN, DATABASE_PATH, TIMEZONE
from database import Database
from handlers import admin_router, booking_router, common_router
from services import ReminderService


async def main() -> None:
    logging.basicConfig(level=logging.INFO)

    if BOT_TOKEN == "PASTE_BOT_TOKEN_HERE":
        raise ValueError("Укажите BOT_TOKEN в файле .env")

    db = Database(DATABASE_PATH)
    db.init()

    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    scheduler = AsyncIOScheduler(timezone=ZoneInfo(TIMEZONE))
    scheduler.start()

    reminder_service = ReminderService(scheduler=scheduler, bot=bot, db=db)
    await reminder_service.restore_jobs()

    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(common_router)
    dp.include_router(booking_router)
    dp.include_router(admin_router)

    try:
        await dp.start_polling(
            bot,
            db=db,
            reminder_service=reminder_service,
        )
    finally:
        scheduler.shutdown(wait=False)
        db.close()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
