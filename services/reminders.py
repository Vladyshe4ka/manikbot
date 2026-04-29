from __future__ import annotations

from datetime import timedelta
from zoneinfo import ZoneInfo

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.date import DateTrigger
from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError

from config import TIMEZONE
from database import Database
from utils.datetime_helpers import combine_datetime, get_now


class ReminderService:
    def __init__(self, scheduler: AsyncIOScheduler, bot: Bot, db: Database) -> None:
        self.scheduler = scheduler
        self.bot = bot
        self.db = db

    @staticmethod
    def make_job_id(appointment_id: int) -> str:
        return f"appointment_reminder_{appointment_id}"

    def schedule_appointment(self, appointment: dict) -> None:
        appointment_dt = combine_datetime(appointment["work_date"], appointment["slot_time"])
        reminder_time = appointment_dt - timedelta(hours=24)
        if reminder_time <= get_now():
            return

        self.scheduler.add_job(
            self.send_reminder,
            trigger=DateTrigger(run_date=reminder_time, timezone=ZoneInfo(TIMEZONE)),
            id=self.make_job_id(int(appointment["id"])),
            replace_existing=True,
            kwargs={
                "user_id": int(appointment["user_id"]),
                "slot_time": appointment["slot_time"],
            },
        )

    def remove_appointment_job(self, appointment_id: int) -> None:
        job = self.scheduler.get_job(self.make_job_id(appointment_id))
        if job:
            job.remove()

    async def restore_jobs(self) -> None:
        for appointment in self.db.get_future_appointments():
            self.schedule_appointment(appointment)

    async def send_reminder(self, user_id: int, slot_time: str) -> None:
        text = (
            "Нагадуємо, що ви записані на <b>манікюр</b> завтра "
            f"о <b>{slot_time}</b>.\nЧекаємо на вас ❤"
        )
        try:
            await self.bot.send_message(chat_id=user_id, text=text)
        except (TelegramBadRequest, TelegramForbiddenError):
            return
