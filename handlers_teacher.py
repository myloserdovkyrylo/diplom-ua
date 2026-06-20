# Обробники для викладача: створення слотів, перегляд та видалення.
from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

import services
import keyboards as kb
from states import SlotCreation
from utils import parse_date, parse_time, is_future, fmt_dt

router = Router()


async def _is_teacher(tg_id) -> bool:
    user = await services.get_user(tg_id)
    return user is not None and user.role == "teacher"


@router.message(F.text == "Створити слот")
async def slot_start(message: Message, state: FSMContext):
    if not await _is_teacher(message.from_user.id):
        await message.answer("Ця дія доступна лише викладачам.")
        return
    await state.set_state(SlotCreation.waiting_date)
    await message.answer("Введіть дату консультації у форматі ДД.ММ.РРРР:")


@router.message(SlotCreation.waiting_date)
async def slot_date(message: Message, state: FSMContext):
    d = parse_date(message.text)
    if d is None:
        await message.answer("Невірний формат дати. Приклад: 25.06.2026")
        return
    await state.update_data(date=d)
    await state.set_state(SlotCreation.waiting_time)
    await message.answer("Введіть час початку у форматі ГГ:ХХ:")


@router.message(SlotCreation.waiting_time)
async def slot_time(message: Message, state: FSMContext):
    t = parse_time(message.text)
    if t is None:
        await message.answer("Невірний формат часу. Приклад: 14:30")
        return
    data = await state.get_data()
    if not is_future(data["date"], t):
        await message.answer("Ця дата й час уже минули. Введіть час ще раз:")
        return
    await state.update_data(time=t)
    await state.set_state(SlotCreation.waiting_duration)
    await message.answer("Введіть тривалість консультації у хвилинах (наприклад, 30):")


@router.message(SlotCreation.waiting_duration)
async def slot_duration(message: Message, state: FSMContext):
    text = message.text.strip()
    if not text.isdigit() or int(text) <= 0:
        await message.answer("Введіть додатне число хвилин, наприклад 30:")
        return
    await state.update_data(duration=int(text))
    await state.set_state(SlotCreation.waiting_weeks)
    await message.answer(
        "На скільки тижнів повторити цей слот?\n"
        "Введіть 1, якщо слот лише один; або, наприклад, 4 — щотижня протягом 4 тижнів:"
    )


@router.message(SlotCreation.waiting_weeks)
async def slot_weeks(message: Message, state: FSMContext):
    text = message.text.strip()
    if not text.isdigit() or not (1 <= int(text) <= 20):
        await message.answer("Введіть число від 1 до 20:")
        return
    weeks = int(text)
    data = await state.get_data()
    if weeks == 1:
        await services.add_slot(message.from_user.id, data["date"], data["time"], data["duration"])
        msg = f"Слот {fmt_dt(data['date'], data['time'])} створено!"
    else:
        n = await services.add_slots_weekly(message.from_user.id, data["date"],
                                            data["time"], data["duration"], weeks)
        msg = f"Створено {n} слотів (щотижня, час {data['time'].strftime('%H:%M')})."
    await state.clear()
    await message.answer(msg, reply_markup=kb.main_menu("teacher"))


@router.message(F.text == "Статистика")
async def teacher_statistics(message: Message):
    if not await _is_teacher(message.from_user.id):
        return
    st = await services.teacher_stats(message.from_user.id)
    await message.answer(
        "Ваша статистика:\n"
        f"• усього слотів: {st['total']}\n"
        f"• зайнятих: {st['booked']}\n"
        f"• вільних: {st['free']}\n"
        f"• проведено консультацій: {st['conducted']}\n"
        f"• скасовано записів: {st['cancelled']}"
    )


@router.message(F.text == "Мої слоти")
async def my_slots(message: Message):
    if not await _is_teacher(message.from_user.id):
        await message.answer("Ця дія доступна лише викладачам.")
        return
    slots = await services.teacher_slots(message.from_user.id)
    if not slots:
        await message.answer("У вас ще немає створених слотів.")
        return
    lines = []
    for sl in slots:
        if sl["booked"]:
            student = await services.slot_booking_student(sl["id"])
            lines.append(f"• {fmt_dt(sl['date'], sl['time'])} — зайнятий ({student})")
        else:
            lines.append(f"• {fmt_dt(sl['date'], sl['time'])} — вільний")
    await message.answer(
        "Ваші слоти:\n" + "\n".join(lines),
        reply_markup=kb.my_slots_keyboard(slots),
    )


@router.callback_query(F.data.startswith("delslot:"))
async def delete_slot(call: CallbackQuery):
    slot_id = int(call.data.split(":")[1])
    ok = await services.delete_slot(slot_id, call.from_user.id)
    if ok:
        await call.message.edit_text("Слот видалено.")
    else:
        await call.answer("Не вдалося видалити (слот зайнятий або не ваш).", show_alert=True)
    await call.answer()
