from aiogram.fsm.state import State, StatesGroup


class BookingStates(StatesGroup):
    choosing_date = State()
    choosing_time = State()
    waiting_name = State()
    waiting_phone = State()
    confirming = State()
