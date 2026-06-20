# Точка входу: створення бота, підключення обробників, запуск.
import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.types import ErrorEvent

from config import settings
from db import init_db
import reminders
import handlers_common
import handlers_teacher
import handlers_student
import handlers_admin


async def on_error(event: ErrorEvent):
    # Глобальний обробник помилок. Ловить збої під час обробки оновлень
    # (зокрема тимчасові мережеві обриви), щоб бот не падав і не засмічував лог.
    logging.warning("Помилка під час обробки оновлення: %s", event.exception)
    return True  # позначаємо, що помилку оброблено


async def main():
    logging.basicConfig(level=logging.INFO)

    bot = Bot(token=settings.BOT_TOKEN)
    dp = Dispatcher()

    # підключаємо всі групи обробників
    dp.include_router(handlers_admin.router)
    dp.include_router(handlers_common.router)
    dp.include_router(handlers_teacher.router)
    dp.include_router(handlers_student.router)

    # реєструємо глобальний обробник помилок
    dp.errors.register(on_error)

    # готуємо базу даних та планувальник
    await init_db()
    reminders.set_bot(bot)
    reminders.scheduler.start()
    await reminders.restore()  # відновлюємо нагадування після перезапуску

    print("Бот запущено. Очікування повідомлень...")
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())