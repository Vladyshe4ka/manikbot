from __future__ import annotations

import calendar
from datetime import date, datetime

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from utils.datetime_helpers import month_label


def build_calendar_keyboard(
    year: int,
    month: int,
    selectable_dates: set[str],
    callback_prefix: str,
    start_date: date,
    end_date: date,
    allow_any_day: bool = False,
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = [
        [
            InlineKeyboardButton(
                text="◀",
                callback_data=f"{callback_prefix}:nav:{_prev_month(year, month)}",
            ),
            InlineKeyboardButton(text=month_label(year, month), callback_data="ignore"),
            InlineKeyboardButton(
                text="▶",
                callback_data=f"{callback_prefix}:nav:{_next_month(year, month)}",
            ),
        ],
        [
            InlineKeyboardButton(text=day_name, callback_data="ignore")
            for day_name in ("Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Нд")
        ],
    ]

    month_calendar = calendar.Calendar(firstweekday=0).monthdayscalendar(year, month)
    for week in month_calendar:
        row: list[InlineKeyboardButton] = []
        for day_number in week:
            if day_number == 0:
                row.append(InlineKeyboardButton(text=" ", callback_data="ignore"))
                continue

            current_date = date(year, month, day_number)
            date_str = current_date.strftime("%Y-%m-%d")
            in_range = start_date <= current_date <= end_date
            selectable = (allow_any_day and in_range) or date_str in selectable_dates

            if selectable:
                row.append(
                    InlineKeyboardButton(
                        text=str(day_number),
                        callback_data=f"{callback_prefix}:pick:{date_str}",
                    )
                )
            elif in_range:
                row.append(
                    InlineKeyboardButton(
                        text=f"{day_number}·",
                        callback_data=f"{callback_prefix}:unavailable:{date_str}",
                    )
                )
            else:
                row.append(InlineKeyboardButton(text=str(day_number), callback_data="ignore"))
        rows.append(row)

    rows.append([InlineKeyboardButton(text="До меню", callback_data="menu:main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def resolve_calendar_month(
    requested: str | None,
    start_date: date,
    end_date: date,
) -> tuple[int, int]:
    if requested:
        parsed = datetime.strptime(requested, "%Y-%m")
        candidate = date(parsed.year, parsed.month, 1)
    else:
        candidate = date(start_date.year, start_date.month, 1)

    min_month = date(start_date.year, start_date.month, 1)
    max_month = date(end_date.year, end_date.month, 1)
    if candidate < min_month:
        candidate = min_month
    if candidate > max_month:
        candidate = max_month

    return candidate.year, candidate.month


def _prev_month(year: int, month: int) -> str:
    month -= 1
    if month == 0:
        year -= 1
        month = 12
    return f"{year:04d}-{month:02d}"


def _next_month(year: int, month: int) -> str:
    month += 1
    if month == 13:
        year += 1
        month = 1
    return f"{year:04d}-{month:02d}"
