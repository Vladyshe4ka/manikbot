from __future__ import annotations

from html import escape
from typing import Any

from utils.datetime_helpers import date_label


def format_booking_details(appointment: dict[str, Any]) -> str:
    username = f"@{escape(appointment['username'])}" if appointment.get("username") else "не вказано"
    return (
        "<b>Ваш запис</b>\n\n"
        f"<b>Дата:</b> {date_label(appointment['work_date'])}\n"
        f"<b>Час:</b> {appointment['slot_time']}\n"
        f"<b>Ім'я:</b> {escape(appointment['full_name'])}\n"
        f"<b>Телефон:</b> {escape(appointment['phone_number'])}\n"
        f"<b>Username:</b> {username}"
    )


def format_admin_notification(appointment: dict[str, Any]) -> str:
    username = f"@{escape(appointment['username'])}" if appointment.get("username") else "не вказано"
    return (
        "<b>Новий запис</b>\n\n"
        f"<b>Дата:</b> {date_label(appointment['work_date'])}\n"
        f"<b>Час:</b> {appointment['slot_time']}\n"
        f"<b>Ім'я:</b> {escape(appointment['full_name'])}\n"
        f"<b>Телефон:</b> {escape(appointment['phone_number'])}\n"
        f"<b>User ID:</b> <code>{appointment['user_id']}</code>\n"
        f"<b>Username:</b> {username}"
    )


def format_schedule_for_admin(
    work_date: str,
    is_closed: bool,
    slots: list[dict[str, Any]],
) -> str:
    lines = [f"<b>Розклад на {date_label(work_date)}</b>"]
    lines.append(f"<b>Статус дня:</b> {'закритий' if is_closed else 'відкритий'}")
    lines.append("")

    if not slots:
        lines.append("Слоти на цей день ще не додані.")
        return "\n".join(lines)

    for slot in slots:
        if slot["appointment_id"]:
            lines.append(
                f"• <b>{slot['slot_time']}</b> — зайнято "
                f"({escape(slot['full_name'])}, {escape(slot['phone_number'])})"
            )
        else:
            lines.append(f"• <b>{slot['slot_time']}</b> — вільно")

    return "\n".join(lines)


def format_channel_schedule(
    work_date: str,
    is_closed: bool,
    slots: list[dict[str, Any]],
) -> str:
    lines = [f"<b>Розклад на {date_label(work_date)}</b>"]

    if is_closed:
        lines.append("")
        lines.append("День закритий для нових записів.")

    if not slots:
        lines.append("")
        lines.append("Слоти ще не додані.")
        return "\n".join(lines)

    lines.append("")
    for slot in slots:
        status = "зайнято" if slot["appointment_id"] else "вільно"
        lines.append(f"• <b>{slot['slot_time']}</b> — {status}")

    return "\n".join(lines)
