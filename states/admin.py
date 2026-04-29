from aiogram.fsm.state import State, StatesGroup


class AdminStates(StatesGroup):
    adding_day = State()
    adding_slot_date = State()
    deleting_slot_date = State()
    toggling_day = State()
    viewing_schedule = State()
    cancelling_booking_date = State()
    cancelling_booking_pick = State()
