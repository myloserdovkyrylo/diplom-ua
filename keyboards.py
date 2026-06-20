# Клавіатури бота (звичайні та інлайн).
from aiogram.types import ReplyKeyboardMarkup, InlineKeyboardMarkup
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder

from utils import fmt_dt


# вибір ролі під час реєстрації
def role_keyboard() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="Я студент", callback_data="role:student")
    kb.button(text="Я викладач", callback_data="role:teacher")
    kb.adjust(1)
    return kb.as_markup()


# головне меню (різне для студента й викладача)
def main_menu(role: str) -> ReplyKeyboardMarkup:
    kb = ReplyKeyboardBuilder()
    if role == "student":
        kb.button(text="Викладачі")
        kb.button(text="Мої записи")
    else:
        kb.button(text="Створити слот")
        kb.button(text="Мої слоти")
        kb.button(text="Статистика")
    kb.button(text="Довідка")
    kb.adjust(2, 1, 1)
    return kb.as_markup(resize_keyboard=True)


# список викладачів для студента
def teachers_keyboard(teachers) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for t in teachers:
        title = t["name"]
        if t["subject"]:
            title += f" ({t['subject']})"
        kb.button(text=title, callback_data=f"teacher:{t['tg_id']}")
    kb.adjust(1)
    return kb.as_markup()


# вільні слоти викладача
def free_slots_keyboard(slots) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for sl in slots:
        kb.button(text=fmt_dt(sl["date"], sl["time"]), callback_data=f"book:{sl['id']}")
    kb.adjust(1)
    return kb.as_markup()


# записи студента з кнопками скасування
def my_bookings_keyboard(bookings) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for b in bookings:
        kb.button(text=f"Скасувати: {fmt_dt(b['date'], b['time'])}",
                  callback_data=f"cancel:{b['booking_id']}")
    kb.adjust(1)
    return kb.as_markup()


# слоти викладача з кнопками видалення
def my_slots_keyboard(slots) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for sl in slots:
        if not sl["booked"]:
            kb.button(text=f"Видалити: {fmt_dt(sl['date'], sl['time'])}",
                      callback_data=f"delslot:{sl['id']}")
    kb.adjust(1)
    return kb.as_markup()
