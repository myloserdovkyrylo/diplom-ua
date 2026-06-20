# Спільні обробники: старт, реєстрація, довідка, скасування діалогу.
from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

import services
import keyboards as kb
from states import Registration

router = Router()

HELP = (
    "ConsultBot — бот для запису на консультації.\n\n"
    "Якщо ви студент:\n"
    "• «Викладачі» — обрати викладача та вільний час, записатися;\n"
    "• «Мої записи» — переглянути або скасувати свої записи.\n\n"
    "Якщо ви викладач:\n"
    "• «Створити слот» — додати час (можна одразу на кілька тижнів);\n"
    "• «Мої слоти» — переглянути або видалити свої слоти;\n"
    "• «Статистика» — показники ваших консультацій.\n\n"
    "Бот сам нагадає про консультацію за добу та за годину.\n"
    "Команда /cancel — скасувати поточну дію."
)


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    user = await services.get_user(message.from_user.id)
    if user is None:
        # новий користувач — пропонуємо обрати роль
        await message.answer(
            "Вітаю в ConsultBot!\nОберіть, будь ласка, свою роль:",
            reply_markup=kb.role_keyboard(),
        )
    else:
        await message.answer("Головне меню:", reply_markup=kb.main_menu(user.role))


@router.callback_query(F.data.startswith("role:"))
async def pick_role(call: CallbackQuery, state: FSMContext):
    role = call.data.split(":")[1]
    await state.update_data(role=role)
    await state.set_state(Registration.waiting_name)
    await call.message.edit_text("Введіть, будь ласка, ваше прізвище та ім'я:")
    await call.answer()


@router.message(Registration.waiting_name)
async def reg_name(message: Message, state: FSMContext):
    name = message.text.strip()
    if len(name) < 3:
        await message.answer("Занадто коротке ім'я. Спробуйте ще раз:")
        return
    await state.update_data(name=name)
    data = await state.get_data()
    if data["role"] == "teacher":
        # для викладача питаємо ще предмет і відділення
        await state.set_state(Registration.waiting_subject)
        await message.answer("Вкажіть навчальний предмет (дисципліну):")
    else:
        await services.add_user(message.from_user.id, name, "student")
        await state.clear()
        await message.answer("Реєстрацію завершено!", reply_markup=kb.main_menu("student"))


@router.message(Registration.waiting_subject)
async def reg_subject(message: Message, state: FSMContext):
    await state.update_data(subject=message.text.strip())
    await state.set_state(Registration.waiting_department)
    await message.answer("Вкажіть відділення (або «-», якщо не потрібно):")


@router.message(Registration.waiting_department)
async def reg_department(message: Message, state: FSMContext):
    dep = message.text.strip()
    if dep == "-":
        dep = ""
    data = await state.get_data()
    await services.add_user(message.from_user.id, data["name"], "teacher",
                            subject=data.get("subject", ""), department=dep)
    await state.clear()
    await message.answer("Реєстрацію викладача завершено!",
                         reply_markup=kb.main_menu("teacher"))


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext):
    await state.clear()
    user = await services.get_user(message.from_user.id)
    role = user.role if user else "student"
    await message.answer("Дію скасовано.", reply_markup=kb.main_menu(role))


@router.message(F.text == "Довідка")
async def show_help(message: Message):
    await message.answer(HELP)
