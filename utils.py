# Допоміжні функції: перевірка та форматування дати й часу.
from datetime import datetime, date, time


def parse_date(text):
    # очікуємо формат ДД.ММ.РРРР, повертаємо date або None
    try:
        return datetime.strptime(text.strip(), "%d.%m.%Y").date()
    except ValueError:
        return None


def parse_time(text):
    # очікуємо формат ГГ:ХХ, повертаємо time або None
    try:
        return datetime.strptime(text.strip(), "%H:%M").time()
    except ValueError:
        return None


def is_future(d: date, t: time) -> bool:
    # перевіряємо, що дата й час ще не минули
    return datetime.combine(d, t) > datetime.now()


def fmt_dt(d: date, t: time) -> str:
    # гарний рядок для виводу користувачу
    return f"{d.strftime('%d.%m.%Y')} о {t.strftime('%H:%M')}"
