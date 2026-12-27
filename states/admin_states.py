from aiogram.fsm.state import State, StatesGroup

class NewService(StatesGroup):
    name = State()
    price = State()
    duration = State()

class Broadcast(StatesGroup):
    text = State()
    confrimation = State()