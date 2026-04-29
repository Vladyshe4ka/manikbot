from __future__ import annotations

from pathlib import Path

from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, FSInputFile, Message

from database import Database
from keyboards import (
    admin_panel_keyboard,
    back_to_main_menu_keyboard,
    booking_manage_keyboard,
    main_menu_keyboard,
    portfolio_keyboard,
)
from utils import bind_admin_if_matches, format_booking_details, is_admin_user


router = Router(name="common")
WORKS_DIR = Path(__file__).resolve().parents[1] / "assets" / "works"
WORKS_MAP = {
    "glitter_pink": {
        "title": "✨ Ніжний блиск",
        "caption": "Ніжний рожевий манікюр з блиском і акцентом на сяйво.",
        "filename": "glitter_pink.png",
    },
    "nude_square": {
        "title": "🎀 Нюд квадрат",
        "caption": "Чистий нюдовий квадрат у м'якому глянцевому стилі.",
        "filename": "nude_square.png",
    },
    "angel_black": {
        "title": "🖤 Angel style",
        "caption": "Контрастний чорно-білий дизайн для сміливого образу.",
        "filename": "angel_black.png",
    },
}


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, db: Database) -> None:
    await state.clear()
    bind_admin_if_matches(db, message.from_user.id, message.from_user.username)
    text = (
        "👋 <b>Ласкаво просимо!</b>\n\n"
        "Я бот для запису на манікюр.\n\n"
        "<b>Оберіть дію:</b>"
    )
    await message.answer(
        text,
        reply_markup=main_menu_keyboard(
            is_admin_user(db, message.from_user.id, message.from_user.username)
        ),
    )


@router.callback_query(F.data == "ignore")
async def ignore_callback(callback: CallbackQuery) -> None:
    await callback.answer()


@router.callback_query(F.data == "menu:main")
async def show_main_menu(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    await state.clear()
    bind_admin_if_matches(db, callback.from_user.id, callback.from_user.username)
    text = (
        "👋 <b>Ласкаво просимо!</b>\n\n"
        "Я бот для запису на манікюр.\n\n"
        "<b>Оберіть дію:</b>"
    )
    await callback.message.answer(
        text,
        reply_markup=main_menu_keyboard(
            is_admin_user(db, callback.from_user.id, callback.from_user.username)
        ),
    )
    await callback.answer()


@router.callback_query(F.data == "menu:prices")
async def show_prices(callback: CallbackQuery) -> None:
    text = "<b>Прайс</b>\n\nФренч — 1000₴\nКвадрат — 500₴"
    await callback.message.answer(text, reply_markup=back_to_main_menu_keyboard())
    await callback.answer()


@router.callback_query(F.data == "menu:portfolio")
async def show_portfolio(callback: CallbackQuery) -> None:
    await callback.message.answer(
        "<b>Роботи</b>\n\nОберіть стиль, який хочете переглянути.",
        reply_markup=portfolio_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("works:"))
async def show_work_example(callback: CallbackQuery) -> None:
    work_key = callback.data.split(":", 1)[1]
    work = WORKS_MAP.get(work_key)
    if not work:
        await callback.answer("Роботу не знайдено.", show_alert=True)
        return

    photo_path = WORKS_DIR / work["filename"]
    if not photo_path.exists():
        await callback.answer("Фото поки недоступне.", show_alert=True)
        return

    await callback.message.answer_photo(
        photo=FSInputFile(photo_path),
        caption=f"<b>{work['title']}</b>\n\n{work['caption']}",
        reply_markup=portfolio_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "menu:my_booking")
async def show_my_booking(callback: CallbackQuery, db: Database) -> None:
    appointment = db.get_user_active_booking(callback.from_user.id)
    if not appointment:
        await callback.message.answer(
            "Зараз у вас немає активного запису.",
            reply_markup=back_to_main_menu_keyboard(),
        )
        await callback.answer()
        return

    await callback.message.answer(
        format_booking_details(appointment),
        reply_markup=booking_manage_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "menu:admin")
async def open_admin_panel(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    await state.clear()
    bind_admin_if_matches(db, callback.from_user.id, callback.from_user.username)
    if not is_admin_user(db, callback.from_user.id, callback.from_user.username):
        await callback.answer("Доступ заборонено.", show_alert=True)
        return

    await callback.message.answer(
        "<b>Адмін-панель</b>\n\nОберіть дію.",
        reply_markup=admin_panel_keyboard(),
    )
    await callback.answer()
