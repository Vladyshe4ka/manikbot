from __future__ import annotations

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from config import MONTH_AHEAD_DAYS, SLOT_INTERVAL_MINUTES, TIMEZONE, WORK_END_HOUR, WORK_START_HOUR


UA_WEEKDAYS = {
    0: "Пн",
    1: "Вт",
    2: "Ср",
    3: "Чт",
    4: "Пт",
    5: "Сб",
    6: "Нд",
}

UA_MONTHS = {
    1: "січня",
    2: "лютого",
    3: "березня",
    4: "квітня",
    5: "травня",
    6: "червня",
    7: "липня",
    8: "серпня",
    9: "вересня",
    10: "жовтня",
    11: "листопада",
    12: "грудня",
}


def get_now() -> datetime:
    return datetime.now(ZoneInfo(TIMEZONE))


def combine_datetime(work_date: str, slot_time: str) -> datetime:
    dt_date = datetime.strptime(work_date, "%Y-%m-%d").date()
    dt_time = datetime.strptime(slot_time, "%H:%M").time()
    return datetime.combine(dt_date, dt_time, tzinfo=ZoneInfo(TIMEZONE))


def get_date_range() -> tuple[date, date]:
    start = get_now().date()
    end = start + timedelta(days=MONTH_AHEAD_DAYS - 1)
    return start, end


def date_label(work_date: str) -> str:
    parsed = datetime.strptime(work_date, "%Y-%m-%d").date()
    weekday = UA_WEEKDAYS[parsed.weekday()]
    return f"{parsed.day} {UA_MONTHS[parsed.month]} ({weekday})"


def month_label(year: int, month: int) -> str:
    month_name = UA_MONTHS[month].capitalize()
    return f"{month_name} {year}"


def build_slot_templates() -> list[str]:
    current = datetime.combine(date.today(), time(hour=WORK_START_HOUR))
    finish = datetime.combine(date.today(), time(hour=WORK_END_HOUR))
    templates: list[str] = []

    while current < finish:
        templates.append(current.strftime("%H:%M"))
        current += timedelta(minutes=SLOT_INTERVAL_MINUTES)

    return templates
