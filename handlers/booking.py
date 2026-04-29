from __future__ import annotations

import re
from html import escape

from aiogram import F, Bot, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from database import Database
from keyboards import (
    back_to_main_menu_keyboard,
    booking_confirmation_keyboard,
    build_calendar_keyboard,
    cancellation_keyboard,
    main_menu_keyboard,
    slots_keyboard,
    subscription_keyboard,
)
from keyboards.calendar import resolve_calendar_month
from services import ReminderService, get_subscription_status, publish_schedule_for_date
from states import BookingStates
from utils import (
    bind_admin_if_matches,
    date_label,
    format_admin_notification,
    format_booking_details,
    get_admin_chat_id,
    get_date_range,
    is_admin_user,
)


router = Router(name="booking")
PHONE_PATTERN = re.compile(r"^\+?[0-9()\- ]{7,20}$")


async def _send_booking_calendar(
    target_message: Message,
    db: Database,
    month: str | None = None,
) -> None:
    start_date, end_date = get_date_range()
    selectable_dates = db.get_available_dates(
        start_date.strftime("%Y-%m-%d"),
        end_date.strftime("%Y-%m-%d"),
    )
    if not selectable_dates:
        await target_message.answer(
            "<b>Вільних дат поки немає.</b>\n\n"
            "Майстер ще не додав робочі дні та слоти для запису.",
            reply_markup=back_to_main_menu_keyboard(),
        )
        return

    year, month_number = resolve_calendar_month(month, start_date, end_date)
    sorted_dates = sorted(selectable_dates)[:5]
    nearest_dates = "\n".join(f"• {date_label(item)}" for item in sorted_dates)
    keyboard = build_calendar_keyboard(
        year=year,
        month=month_number,
        selectable_dates=selectable_dates,
        callback_prefix="booking",
        start_date=start_date,
        end_date=end_date,
    )
    text = (
        "<b>Оберіть дату запису</b>\n\n"
        "Дати з крапкою зараз недоступні для запису.\n\n"
        "<b>Найближчі вільні дати:</b>\n"
        f"{nearest_dates}"
    )
    await target_message.answer(text, reply_markup=keyboard)


async def _ask_for_subscription(callback: CallbackQuery) -> None:
    await callback.message.answer(
        "Для запису необхідно підписатися на канал",
        reply_markup=subscription_keyboard(),
    )


async def _handle_subscription_issue(callback: CallbackQuery, reason: str | None) -> None:
    if reason == "bot_not_in_channel":
        await callback.message.answer(
            "Бот ще не доданий до каналу як учасник або адміністратор, тому перевірка підписки зараз недоступна."
        )
        return
    if reason == "member_list_inaccessible":
        await callback.message.answer(
            "Telegram поки не дає боту доступ до списку підписників каналу. "
            "Додайте бота адміністратором каналу та спробуйте ще раз."
        )
        return

    await _ask_for_subscription(callback)


@router.callback_query(F.data == "menu:book")
async def start_booking(
    callback: CallbackQuery,
    state: FSMContext,
    bot: Bot,
    db: Database,
) -> None:
    bind_admin_if_matches(db, callback.from_user.id, callback.from_user.username)

    active_booking = db.get_user_active_booking(callback.from_user.id)
    if active_booking:
        await callback.message.answer(
            "У вас уже є активний запис. Спочатку скасуйте його, якщо хочете обрати інший час.",
            reply_markup=cancellation_keyboard(),
        )
        await callback.answer()
        return

    is_subscribed, reason = await get_subscription_status(bot, callback.from_user.id)
    if not is_subscribed:
        await state.clear()
        await _handle_subscription_issue(callback, reason)
        await callback.answer()
        return

    await state.set_state(BookingStates.choosing_date)
    await _send_booking_calendar(callback.message, db)
    await callback.answer()


@router.callback_query(F.data == "subscription:check")
async def check_subscription_callback(
    callback: CallbackQuery,
    state: FSMContext,
    bot: Bot,
    db: Database,
) -> None:
    bind_admin_if_matches(db, callback.from_user.id, callback.from_user.username)

    is_subscribed, reason = await get_subscription_status(bot, callback.from_user.id)
    if not is_subscribed:
        if reason == "not_subscribed":
            await callback.answer("Підписку поки не знайдено.", show_alert=True)
        elif reason == "bot_not_in_channel":
            await callback.answer("Бот ще не доданий до каналу.", show_alert=True)
        elif reason == "member_list_inaccessible":
            await callback.answer("Бот не має доступу до списку підписників каналу.", show_alert=True)
        else:
            await callback.answer("Не вдалося перевірити підписку.", show_alert=True)
        return

    active_booking = db.get_user_active_booking(callback.from_user.id)
    if active_booking:
        await callback.message.answer(
            "Підписку підтверджено, але у вас уже є активний запис.",
            reply_markup=cancellation_keyboard(),
        )
        await callback.answer()
        return

    await state.set_state(BookingStates.choosing_date)
    await callback.message.answer("Підписку підтверджено. Тепер можна обрати дату запису.")
    await _send_booking_calendar(callback.message, db)
    await callback.answer()


@router.callback_query(F.data.startswith("booking:nav:"))
async def booking_calendar_nav(
    callback: CallbackQuery,
    state: FSMContext,
    db: Database,
) -> None:
    await state.set_state(BookingStates.choosing_date)
    requested_month = callback.data.split(":")[2]
    await _send_booking_calendar(callback.message, db, requested_month)
    await callback.answer()


@router.callback_query(F.data.startswith("booking:pick:"))
async def pick_booking_date(
    callback: CallbackQuery,
    state: FSMContext,
    db: Database,
) -> None:
    work_date = callback.data.split(":")[2]
    available_slots = db.get_available_slots(work_date)
    if not available_slots:
        await callback.answer("На цю дату вже немає вільних слотів.", show_alert=True)
        await _send_booking_calendar(callback.message, db)
        return

    await state.update_data(work_date=work_date)
    await state.set_state(BookingStates.choosing_time)
    await callback.message.answer(
        f"<b>Дата:</b> {date_label(work_date)}\n\nОберіть зручний час.",
        reply_markup=slots_keyboard(
            work_date=work_date,
            slots=available_slots,
            callback_prefix="booking:slot",
            back_callback="menu:book",
        ),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("booking:unavailable:"))
async def unavailable_booking_date(callback: CallbackQuery) -> None:
    await callback.answer("На цю дату зараз немає вільних слотів.", show_alert=True)


@router.callback_query(F.data.startswith("booking:slot:"))
async def pick_booking_time(callback: CallbackQuery, state: FSMContext) -> None:
    _, _, work_date, raw_time = callback.data.split(":")
    slot_time = raw_time.replace(".", ":")

    await state.update_data(work_date=work_date, slot_time=slot_time)
    await state.set_state(BookingStates.waiting_name)
    await callback.message.answer(
        f"Ви обрали <b>{date_label(work_date)}</b> на <b>{slot_time}</b>.\n\nВведіть ваше ім'я.",
        reply_markup=back_to_main_menu_keyboard(),
    )
    await callback.answer()


@router.message(BookingStates.waiting_name)
async def receive_name(message: Message, state: FSMContext) -> None:
    full_name = message.text.strip()
    if len(full_name) < 2:
        await message.answer("Будь ласка, введіть коректне ім'я.")
        return

    await state.update_data(full_name=full_name)
    await state.set_state(BookingStates.waiting_phone)
    await message.answer(
        "Введіть номер телефону у форматі <code>+380991234567</code>.",
        reply_markup=back_to_main_menu_keyboard(),
    )


@router.message(BookingStates.waiting_phone)
async def receive_phone(message: Message, state: FSMContext) -> None:
    phone_number = message.text.strip()
    if not PHONE_PATTERN.fullmatch(phone_number):
        await message.answer("Не вдалося розпізнати номер телефону. Спробуйте ще раз.")
        return

    await state.update_data(phone_number=phone_number)
    data = await state.get_data()
    await state.set_state(BookingStates.confirming)
    text = (
        "<b>Підтвердьте запис</b>\n\n"
        f"<b>Дата:</b> {date_label(data['work_date'])}\n"
        f"<b>Час:</b> {data['slot_time']}\n"
        f"<b>Ім'я:</b> {escape(data['full_name'])}\n"
        f"<b>Телефон:</b> {escape(phone_number)}"
    )
    await message.answer(text, reply_markup=booking_confirmation_keyboard())


@router.callback_query(F.data == "booking:abort")
async def abort_booking(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    await state.clear()
    await callback.message.answer(
        "Оформлення запису скасовано.",
        reply_markup=main_menu_keyboard(
            is_admin_user(db, callback.from_user.id, callback.from_user.username)
        ),
    )
    await callback.answer()


@router.callback_query(F.data == "booking:confirm")
async def confirm_booking(
    callback: CallbackQuery,
    state: FSMContext,
    db: Database,
    bot: Bot,
    reminder_service: ReminderService,
) -> None:
    bind_admin_if_matches(db, callback.from_user.id, callback.from_user.username)

    data = await state.get_data()
    required_keys = {"work_date", "slot_time", "full_name", "phone_number"}
    if not required_keys.issubset(data):
        await state.clear()
        await callback.message.answer(
            "Стан запису втрачено. Будь ласка, почніть знову.",
            reply_markup=main_menu_keyboard(
                is_admin_user(db, callback.from_user.id, callback.from_user.username)
            ),
        )
        await callback.answer()
        return

    if db.get_user_active_booking(callback.from_user.id):
        await state.clear()
        await callback.message.answer(
            "У вас уже є активний запис.",
            reply_markup=cancellation_keyboard(),
        )
        await callback.answer()
        return

    is_subscribed, reason = await get_subscription_status(bot, callback.from_user.id)
    if not is_subscribed:
        await state.clear()
        await _handle_subscription_issue(callback, reason)
        await callback.answer()
        return

    appointment_id = db.create_appointment(
        user_id=callback.from_user.id,
        username=callback.from_user.username,
        full_name=data["full_name"],
        phone_number=data["phone_number"],
        work_date=data["work_date"],
        slot_time=data["slot_time"],
    )
    if appointment_id is None:
        await state.clear()
        await callback.message.answer(
            "Цей слот уже зайняли. Будь ласка, оберіть інший час.",
            reply_markup=main_menu_keyboard(
                is_admin_user(db, callback.from_user.id, callback.from_user.username)
            ),
        )
        await callback.answer()
        return

    appointment = db.get_appointment(appointment_id)
    reminder_service.schedule_appointment(appointment)

    admin_chat_id = get_admin_chat_id(db)
    if admin_chat_id is not None:
        await bot.send_message(chat_id=admin_chat_id, text=format_admin_notification(appointment))

    await publish_schedule_for_date(bot, db, appointment["work_date"])

    await state.clear()
    await callback.message.answer(
        "<b>Запис успішно створено.</b>\n\nДеталі відправлено майстру.",
        reply_markup=cancellation_keyboard(),
    )
    await callback.message.answer(format_booking_details(appointment))
    await callback.answer("Запис підтверджено.")


@router.callback_query(F.data == "booking:cancel")
async def cancel_booking(
    callback: CallbackQuery,
    db: Database,
    bot: Bot,
    reminder_service: ReminderService,
) -> None:
    appointment = db.cancel_user_appointment(callback.from_user.id)
    if not appointment:
        await callback.message.answer(
            "Немає активного запису для скасування.",
            reply_markup=main_menu_keyboard(
                is_admin_user(db, callback.from_user.id, callback.from_user.username)
            ),
        )
        await callback.answer()
        return

    reminder_service.remove_appointment_job(int(appointment["id"]))
    await publish_schedule_for_date(bot, db, appointment["work_date"])

    await callback.message.answer(
        "<b>Запис скасовано</b>\n\n"
        f"Дата: {date_label(appointment['work_date'])}\n"
        f"Час: {appointment['slot_time']}",
        reply_markup=main_menu_keyboard(
            is_admin_user(db, callback.from_user.id, callback.from_user.username)
        ),
    )

    admin_chat_id = get_admin_chat_id(db)
    if admin_chat_id is not None:
        await bot.send_message(
            chat_id=admin_chat_id,
            text=(
                "<b>Клієнт скасував запис</b>\n\n"
                f"<b>Дата:</b> {date_label(appointment['work_date'])}\n"
                f"<b>Час:</b> {appointment['slot_time']}\n"
                f"<b>Ім'я:</b> {escape(appointment['full_name'])}\n"
                f"<b>Телефон:</b> {escape(appointment['phone_number'])}"
            ),
        )

    await callback.answer("Запис скасовано.")
