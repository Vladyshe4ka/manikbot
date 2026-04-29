from __future__ import annotations

from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from config import CHANNEL_LINK


def main_menu_keyboard(is_admin: bool) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="📅 Записатися", callback_data="menu:book")
    builder.button(text="❌ Скасувати запис", callback_data="booking:cancel")
    builder.button(text="💰 Прайс", callback_data="menu:prices")
    builder.button(text="🖼️ Роботи", callback_data="menu:portfolio")
    if is_admin:
        builder.button(text="🔐 Адмін-панель", callback_data="menu:admin")
        builder.adjust(2, 2, 1)
    else:
        builder.adjust(2, 2)
    return builder.as_markup()


def portfolio_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✨ Ніжний блиск", callback_data="works:glitter_pink")
    builder.button(text="🎀 Нюд квадрат", callback_data="works:nude_square")
    builder.button(text="🖤 Angel style", callback_data="works:angel_black")
    builder.button(text="До меню", callback_data="menu:main")
    builder.adjust(1)
    return builder.as_markup()


def subscription_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="Підписатися", url=CHANNEL_LINK)
    builder.button(text="Перевірити підписку", callback_data="subscription:check")
    builder.button(text="До меню", callback_data="menu:main")
    builder.adjust(1)
    return builder.as_markup()


def slots_keyboard(
    work_date: str,
    slots: list[str],
    callback_prefix: str,
    back_callback: str,
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for slot in slots:
        builder.button(
            text=slot,
            callback_data=f"{callback_prefix}:{work_date}:{slot.replace(':', '.')}",
        )
    builder.button(text="Назад", callback_data=back_callback)
    builder.button(text="До меню", callback_data="menu:main")
    builder.adjust(3)
    return builder.as_markup()


def booking_confirmation_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="Підтвердити", callback_data="booking:confirm")
    builder.button(text="Скасувати", callback_data="booking:abort")
    builder.adjust(1)
    return builder.as_markup()


def cancellation_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="Скасувати запис", callback_data="booking:cancel")
    builder.button(text="До меню", callback_data="menu:main")
    builder.adjust(1)
    return builder.as_markup()


def booking_manage_keyboard() -> InlineKeyboardMarkup:
    return cancellation_keyboard()


def back_to_main_menu_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="До меню", callback_data="menu:main")
    return builder.as_markup()


def admin_panel_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="Додати робочий день", callback_data="admin:add_day")
    builder.button(text="Додати слот", callback_data="admin:add_slot")
    builder.button(text="Видалити слот", callback_data="admin:delete_slot")
    builder.button(text="Закрити / відкрити день", callback_data="admin:toggle_day")
    builder.button(text="Переглянути розклад", callback_data="admin:view_schedule")
    builder.button(text="Скасувати запис клієнта", callback_data="admin:cancel_booking")
    builder.button(text="До меню", callback_data="menu:main")
    builder.adjust(1)
    return builder.as_markup()


def time_template_keyboard(
    work_date: str,
    slots: list[str],
    action: str,
    back_callback: str,
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for slot in slots:
        builder.button(
            text=slot,
            callback_data=f"{action}:{work_date}:{slot.replace(':', '.')}",
        )
    builder.button(text="Назад", callback_data=back_callback)
    builder.button(text="До адмін-панелі", callback_data="menu:admin")
    builder.adjust(3)
    return builder.as_markup()
