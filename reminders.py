# Планувальник автоматичних нагадувань про консультації.
from datetime import datetime, timedelta

from apscheduler.schedulers.asyncio import AsyncIOScheduler

import services
from config import settings
from utils import fmt_dt

scheduler = AsyncIOScheduler(timezone=settings.TIMEZONE)
bot = None  # сюди main.py покладе об'єкт бота


def set_bot(b):
    global bot
    bot = b


async def _send(booking_id, kind):
    # функція, яку викликає планувальник у потрібний час
    booking = await services.get_booking_simple(booking_id)
    if booking is None or bot is None:
        return
    when = fmt_dt(booking["date"], booking["time"])
    if kind == "day":
        text = f"Нагадування: завтра у вас консультація — {when}."
    else:
        text = f"Нагадування: вже за годину у вас консультація — {when}."
    try:
        await bot.send_message(booking["student_tg_id"], text)
    except Exception as e:
        print("Не вдалося надіслати нагадування:", e)


def schedule(booking_id, student_tg_id, d, t):
    # ставимо два завдання: за добу і за годину до консультації
    moment = datetime.combine(d, t)
    plan = {
        "day": moment - timedelta(hours=settings.REMIND_BEFORE_DAY),
        "hour": moment - timedelta(hours=settings.REMIND_BEFORE_HOUR),
    }
    now = datetime.now()
    for kind, run_at in plan.items():
        if run_at <= now:
            continue  # цей час уже минув
        scheduler.add_job(
            _send, "date", run_date=run_at,
            args=[booking_id, kind],
            id=f"r_{booking_id}_{kind}", replace_existing=True,
        )


def unschedule(booking_id):
    # прибираємо нагадування при скасуванні запису
    for kind in ("day", "hour"):
        job = scheduler.get_job(f"r_{booking_id}_{kind}")
        if job:
            job.remove()


async def restore():
    # після перезапуску бота відновлюємо нагадування з бази
    for b in await services.active_bookings():
        schedule(b["booking_id"], b["student_tg_id"], b["date"], b["time"])
