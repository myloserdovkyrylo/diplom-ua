# Стани скінченного автомата (FSM) для покрокових діалогів.
from aiogram.fsm.state import StatesGroup, State


# реєстрація користувача
class Registration(StatesGroup):
    waiting_name = State()
    waiting_subject = State()      # лише для викладача
    waiting_department = State()   # лише для викладача


# створення слота консультації викладачем
class SlotCreation(StatesGroup):
    waiting_date = State()
    waiting_time = State()
    waiting_duration = State()
    waiting_weeks = State()       # на скільки тижнів повторити слот


# розсилка повідомлення від адміністратора
class Broadcast(StatesGroup):
    waiting_text = State()
