from aiogram.fsm.state import State, StatesGroup


class RegisterStates(StatesGroup):
    waiting_phone = State()


class SearchStates(StatesGroup):
    waiting_text = State()


class FilterStates(StatesGroup):
    origin = State()
    destination = State()
    cargo_type = State()
    vehicle_type = State()
    weight = State()
