# Обробники для студента: вибір викладача, запис, перегляд і скасування.
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery

import services
import keyboards as kb
import reminders
from utils import fmt_dt

router = Router()


@router.message(F.text == "Викладачі")
async def teachers(message: Message):
    teachers_list = await services.get_teachers()
    if not teachers_list:
        await message.answer("Поки що немає зареєстрованих викладачів.")
        return
    await message.answer("Оберіть викладача:", reply_markup=kb.teachers_keyboard(teachers_list))


@router.callback_query(F.data.startswith("teacher:"))
async def show_free(call: CallbackQuery):
    teacher_tg_id = int(call.data.split(":")[1])
    slots = await services.free_slots(teacher_tg_id)
    if not slots:
        await call.message.edit_text("У цього викладача немає вільних слотів.")
        await call.answer()
        return
    await call.message.edit_text("Оберіть вільний час для запису:",
                                 reply_markup=kb.free_slots_keyboard(slots))
    await call.answer()


@router.callback_query(F.data.startswith("book:"))
async def book(call: CallbackQuery):
    slot_id = int(call.data.split(":")[1])
    info = await services.create_booking(call.from_user.id, slot_id)
    if info is None:
        await call.answer("На жаль, цей слот уже зайняли.", show_alert=True)
        return
    # ставимо нагадування
    reminders.schedule(info["booking_id"], call.from_user.id, info["date"], info["time"])
    await call.message.edit_text(f"Ви записані на консультацію {fmt_dt(info['date'], info['time'])}.")
    await call.answer("Запис підтверджено")
    # повідомляємо викладача
    student = await services.get_user(call.from_user.id)
    name = student.full_name if student else "Студент"
    try:
        await call.bot.send_message(
            info["teacher_tg_id"],
            f"Новий запис: {name} — {fmt_dt(info['date'], info['time'])}.",
        )
    except Exception:
        pass  # викладач міг не запускати бота


@router.message(F.text == "Мої записи")
async def my_bookings(message: Message):
    bookings = await services.student_bookings(message.from_user.id)
    if not bookings:
        await message.answer("У вас немає активних записів.")
        return
    text = "Ваші записи:\n" + "\n".join(
        f"• {fmt_dt(b['date'], b['time'])}" for b in bookings
    )
    await message.answer(text, reply_markup=kb.my_bookings_keyboard(bookings))


@router.callback_query(F.data.startswith("cancel:"))
async def cancel(call: CallbackQuery):
    booking_id = int(call.data.split(":")[1])
    info = await services.cancel_booking(booking_id, student_tg_id=call.from_user.id)
    if info is None:
        await call.answer("Запис не знайдено або вже скасовано.", show_alert=True)
        return
    reminders.unschedule(booking_id)
    await call.message.edit_text("Запис скасовано.")
    await call.answer()
    # повідомляємо викладача про скасування
    if info["teacher_tg_id"]:
        try:
            await call.bot.send_message(
                info["teacher_tg_id"],
                f"Скасовано запис на {fmt_dt(info['date'], info['time'])}.",
            )
        except Exception:
            pass
