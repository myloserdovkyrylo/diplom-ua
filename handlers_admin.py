# Обробники для адміністратора. Адмін визначається за tg_id у налаштуваннях.
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from aiogram.utils.keyboard import ReplyKeyboardBuilder

import services
from config import settings
from states import Broadcast

router = Router()


def is_admin(tg_id) -> bool:
    # перевіряємо, чи є користувач у списку адміністраторів
    return tg_id in settings.admin_ids()


def admin_menu():
    kb = ReplyKeyboardBuilder()
    kb.button(text="Статистика системи")
    kb.button(text="Користувачі")
    kb.button(text="Розсилка")
    kb.adjust(2, 1)
    return kb.as_markup(resize_keyboard=True)


@router.message(Command("admin"))
async def admin_start(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("У вас немає прав адміністратора.")
        return
    await message.answer("Панель адміністратора:", reply_markup=admin_menu())


@router.message(F.text == "Статистика системи")
async def sys_stats(message: Message):
    if not is_admin(message.from_user.id):
        return
    st = await services.system_stats()
    await message.answer(
        "Статистика системи:\n"
        f"• користувачів: {st['users']} (студентів: {st['students']}, викладачів: {st['teachers']})\n"
        f"• слотів: {st['slots']}\n"
        f"• активних записів: {st['active_bookings']}\n"
        f"• усього записів: {st['total_bookings']}"
    )


@router.message(F.text == "Користувачі")
async def users_list(message: Message):
    if not is_admin(message.from_user.id):
        return
    users = await services.list_users()
    if not users:
        await message.answer("Користувачів ще немає.")
        return
    lines = []
    for u in users:
        role = "викладач" if u["role"] == "teacher" else "студент"
        extra = f" — {u['subject']}" if u["subject"] else ""
        lines.append(f"• {u['name']} ({role}){extra}")
    # Telegram обмежує довжину повідомлення, тому ділимо на частини
    text = "Користувачі:\n" + "\n".join(lines)
    for i in range(0, len(text), 3500):
        await message.answer(text[i:i + 3500])


@router.message(F.text == "Розсилка")
async def broadcast_start(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await state.set_state(Broadcast.waiting_text)
    await message.answer("Введіть текст повідомлення для розсилки всім користувачам:")


@router.message(Broadcast.waiting_text)
async def broadcast_send(message: Message, state: FSMContext):
    await state.clear()
    ids = await services.all_user_ids()
    sent = 0
    for uid in ids:
        try:
            await message.bot.send_message(uid, message.text)
            sent += 1
        except Exception:
            pass  # користувач міг заблокувати бота
    await message.answer(f"Розсилку завершено. Надіслано: {sent} з {len(ids)}.",
                         reply_markup=admin_menu())
