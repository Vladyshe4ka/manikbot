from __future__ import annotations

from aiogram import F, Bot, Router
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from database import Database
from keyboards import (
    admin_panel_keyboard,
    back_to_main_menu_keyboard,
    build_calendar_keyboard,
    slots_keyboard,
    time_template_keyboard,
)
from keyboards.calendar import resolve_calendar_month
from services import ReminderService, publish_schedule_for_date
from states import AdminStates
from utils import (
    bind_admin_if_matches,
    build_slot_templates,
    date_label,
    format_schedule_for_admin,
    get_date_range,
    is_admin_user,
)


router = Router(name="admin")


def _admin_booking_keyboard(appointments: list[dict]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for appointment in appointments:
        builder.button(
            text=f"{appointment['slot_time']} — {appointment['full_name']}",
            callback_data=f"admin:cancel_appt:{appointment['id']}",
        )
    builder.button(text="До адмін-панелі", callback_data="menu:admin")
    builder.adjust(1)
    return builder.as_markup()


async def _send_admin_calendar(
    target_message: Message,
    prefix: str,
    text: str,
    month: str | None = None,
) -> None:
    start_date, end_date = get_date_range()
    year, month_number = resolve_calendar_month(month, start_date, end_date)
    keyboard = build_calendar_keyboard(
        year=year,
        month=month_number,
        selectable_dates=set(),
        callback_prefix=prefix,
        start_date=start_date,
        end_date=end_date,
        allow_any_day=True,
    )
    await target_message.answer(text, reply_markup=keyboard)


def _require_admin(callback: CallbackQuery, db: Database) -> bool:
    bind_admin_if_matches(db, callback.from_user.id, callback.from_user.username)
    return is_admin_user(db, callback.from_user.id, callback.from_user.username)


@router.callback_query(F.data == "admin:add_day")
async def admin_add_day(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    if not _require_admin(callback, db):
        await callback.answer("Доступ заборонено.", show_alert=True)
        return

    await state.set_state(AdminStates.adding_day)
    await _send_admin_calendar(
        callback.message,
        prefix="admin_day",
        text="<b>Оберіть дату, яку потрібно зробити робочою.</b>",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_day:nav:"))
async def admin_add_day_nav(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminStates.adding_day)
    requested_month = callback.data.split(":")[2]
    await _send_admin_calendar(
        callback.message,
        prefix="admin_day",
        text="<b>Оберіть дату, яку потрібно зробити робочою.</b>",
        month=requested_month,
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_day:pick:"))
async def admin_add_day_pick(
    callback: CallbackQuery,
    db: Database,
    bot: Bot,
    state: FSMContext,
) -> None:
    work_date = callback.data.split(":")[2]
    db.add_working_day(work_date)
    db.set_day_closed(work_date, False)
    await publish_schedule_for_date(bot, db, work_date)
    await state.clear()
    await callback.message.answer(
        f"Робочий день <b>{date_label(work_date)}</b> додано.",
        reply_markup=admin_panel_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "admin:add_slot")
async def admin_add_slot(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    if not _require_admin(callback, db):
        await callback.answer("Доступ заборонено.", show_alert=True)
        return

    await state.set_state(AdminStates.adding_slot_date)
    await _send_admin_calendar(
        callback.message,
        prefix="admin_slot_date",
        text="<b>Оберіть дату для додавання слотів.</b>",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_slot_date:nav:"))
async def admin_add_slot_nav(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminStates.adding_slot_date)
    requested_month = callback.data.split(":")[2]
    await _send_admin_calendar(
        callback.message,
        prefix="admin_slot_date",
        text="<b>Оберіть дату для додавання слотів.</b>",
        month=requested_month,
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_slot_date:pick:"))
async def admin_add_slot_pick(callback: CallbackQuery, db: Database) -> None:
    work_date = callback.data.split(":")[2]
    db.add_working_day(work_date)
    await callback.message.answer(
        f"<b>Дата:</b> {date_label(work_date)}\n\nОберіть час, який потрібно додати.",
        reply_markup=time_template_keyboard(
            work_date=work_date,
            slots=build_slot_templates(),
            action="admin:add_slot_time",
            back_callback="admin:add_slot",
        ),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin:add_slot_time:"))
async def admin_add_slot_time(
    callback: CallbackQuery,
    db: Database,
    bot: Bot,
) -> None:
    _, _, work_date, raw_time = callback.data.split(":")
    slot_time = raw_time.replace(".", ":")
    created = db.add_time_slot(work_date, slot_time)
    await publish_schedule_for_date(bot, db, work_date)
    text = "Слот додано." if created else "Такий слот уже існує."
    await callback.message.answer(
        f"{text}\n\n<b>Дата:</b> {date_label(work_date)}",
        reply_markup=time_template_keyboard(
            work_date=work_date,
            slots=build_slot_templates(),
            action="admin:add_slot_time",
            back_callback="admin:add_slot",
        ),
    )
    await callback.answer()


@router.callback_query(F.data == "admin:delete_slot")
async def admin_delete_slot(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    if not _require_admin(callback, db):
        await callback.answer("Доступ заборонено.", show_alert=True)
        return

    await state.set_state(AdminStates.deleting_slot_date)
    await _send_admin_calendar(
        callback.message,
        prefix="admin_delete_slot",
        text="<b>Оберіть дату, на якій потрібно видалити слот.</b>",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_delete_slot:nav:"))
async def admin_delete_slot_nav(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminStates.deleting_slot_date)
    requested_month = callback.data.split(":")[2]
    await _send_admin_calendar(
        callback.message,
        prefix="admin_delete_slot",
        text="<b>Оберіть дату, на якій потрібно видалити слот.</b>",
        month=requested_month,
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_delete_slot:pick:"))
async def admin_delete_slot_pick(callback: CallbackQuery, db: Database) -> None:
    work_date = callback.data.split(":")[2]
    slots = [slot["slot_time"] for slot in db.get_slots_for_date(work_date)]
    if not slots:
        await callback.message.answer(
            "На цей день слотів немає.",
            reply_markup=admin_panel_keyboard(),
        )
        await callback.answer()
        return

    await callback.message.answer(
        f"<b>Дата:</b> {date_label(work_date)}\n\nОберіть слот для видалення.",
        reply_markup=slots_keyboard(
            work_date=work_date,
            slots=slots,
            callback_prefix="admin:delete_slot_time",
            back_callback="admin:delete_slot",
        ),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin:delete_slot_time:"))
async def admin_delete_slot_time(
    callback: CallbackQuery,
    db: Database,
    bot: Bot,
) -> None:
    _, _, work_date, raw_time = callback.data.split(":")
    slot_time = raw_time.replace(".", ":")
    deleted = db.delete_time_slot(work_date, slot_time)
    await publish_schedule_for_date(bot, db, work_date)
    text = (
        f"Слот <b>{slot_time}</b> видалено."
        if deleted
        else "Не вдалося видалити слот. Якщо він зайнятий, спочатку скасуйте запис клієнта."
    )
    await callback.message.answer(text, reply_markup=admin_panel_keyboard())
    await callback.answer()


@router.callback_query(F.data == "admin:toggle_day")
async def admin_toggle_day(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    if not _require_admin(callback, db):
        await callback.answer("Доступ заборонено.", show_alert=True)
        return

    await state.set_state(AdminStates.toggling_day)
    await _send_admin_calendar(
        callback.message,
        prefix="admin_toggle",
        text="<b>Оберіть дату, яку потрібно закрити або відкрити.</b>",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_toggle:nav:"))
async def admin_toggle_day_nav(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminStates.toggling_day)
    requested_month = callback.data.split(":")[2]
    await _send_admin_calendar(
        callback.message,
        prefix="admin_toggle",
        text="<b>Оберіть дату, яку потрібно закрити або відкрити.</b>",
        month=requested_month,
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_toggle:pick:"))
async def admin_toggle_day_pick(
    callback: CallbackQuery,
    db: Database,
    bot: Bot,
    state: FSMContext,
) -> None:
    work_date = callback.data.split(":")[2]
    new_state = not db.is_day_closed(work_date)
    db.set_day_closed(work_date, new_state)
    await publish_schedule_for_date(bot, db, work_date)
    await state.clear()
    await callback.message.answer(
        f"День <b>{date_label(work_date)}</b> тепер {'закритий' if new_state else 'відкритий'}.",
        reply_markup=admin_panel_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "admin:view_schedule")
async def admin_view_schedule(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    if not _require_admin(callback, db):
        await callback.answer("Доступ заборонено.", show_alert=True)
        return

    await state.set_state(AdminStates.viewing_schedule)
    await _send_admin_calendar(
        callback.message,
        prefix="admin_view",
        text="<b>Оберіть дату для перегляду розкладу.</b>",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_view:nav:"))
async def admin_view_schedule_nav(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminStates.viewing_schedule)
    requested_month = callback.data.split(":")[2]
    await _send_admin_calendar(
        callback.message,
        prefix="admin_view",
        text="<b>Оберіть дату для перегляду розкладу.</b>",
        month=requested_month,
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_view:pick:"))
async def admin_view_schedule_pick(
    callback: CallbackQuery,
    db: Database,
    state: FSMContext,
) -> None:
    work_date = callback.data.split(":")[2]
    text = format_schedule_for_admin(work_date, db.is_day_closed(work_date), db.get_slots_for_date(work_date))
    await state.clear()
    await callback.message.answer(text, reply_markup=back_to_main_menu_keyboard())
    await callback.answer()


@router.callback_query(F.data == "admin:cancel_booking")
async def admin_cancel_booking(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    if not _require_admin(callback, db):
        await callback.answer("Доступ заборонено.", show_alert=True)
        return

    await state.set_state(AdminStates.cancelling_booking_date)
    await _send_admin_calendar(
        callback.message,
        prefix="admin_cancel",
        text="<b>Оберіть дату, на якій потрібно скасувати запис клієнта.</b>",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_cancel:nav:"))
async def admin_cancel_booking_nav(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminStates.cancelling_booking_date)
    requested_month = callback.data.split(":")[2]
    await _send_admin_calendar(
        callback.message,
        prefix="admin_cancel",
        text="<b>Оберіть дату, на якій потрібно скасувати запис клієнта.</b>",
        month=requested_month,
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_cancel:pick:"))
async def admin_cancel_booking_pick(
    callback: CallbackQuery,
    db: Database,
    state: FSMContext,
) -> None:
    work_date = callback.data.split(":")[2]
    appointments = db.get_appointments_for_date(work_date)
    if not appointments:
        await callback.message.answer(
            "На цю дату активних записів немає.",
            reply_markup=admin_panel_keyboard(),
        )
        await callback.answer()
        return

    await state.set_state(AdminStates.cancelling_booking_pick)
    await callback.message.answer(
        f"<b>Записи на {date_label(work_date)}</b>\n\nОберіть клієнта для скасування.",
        reply_markup=_admin_booking_keyboard(appointments),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin:cancel_appt:"))
async def admin_cancel_appointment(
    callback: CallbackQuery,
    db: Database,
    bot: Bot,
    reminder_service: ReminderService,
    state: FSMContext,
) -> None:
    appointment_id = int(callback.data.split(":")[2])
    appointment = db.cancel_appointment(appointment_id)
    if not appointment:
        await callback.answer("Запис уже було скасовано.", show_alert=True)
        return

    reminder_service.remove_appointment_job(appointment_id)
    await publish_schedule_for_date(bot, db, appointment["work_date"])
    await state.clear()

    try:
        await bot.send_message(
            chat_id=appointment["user_id"],
            text=(
                "<b>Ваш запис було скасовано адміністратором.</b>\n\n"
                f"<b>Дата:</b> {date_label(appointment['work_date'])}\n"
                f"<b>Час:</b> {appointment['slot_time']}"
            ),
        )
    except (TelegramBadRequest, TelegramForbiddenError):
        pass

    await callback.message.answer(
        "Запис клієнта скасовано.",
        reply_markup=admin_panel_keyboard(),
    )
    await callback.answer()
