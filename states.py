from aiogram.fsm.state import State, StatesGroup

class RegisterState(StatesGroup):
    role = State()
    passenger_name = State()
    passenger_phone = State()
    driver_name = State()
    driver_phone = State()
    driver_car = State()

class TaxiOrderState(StatesGroup):
    region = State()
    destination = State()
    time = State()
    passengers = State()

class PostState(StatesGroup):
    from_place = State()
    to_place = State()
    description = State()
