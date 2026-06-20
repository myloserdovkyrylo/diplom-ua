# Робота з базою даних: функції для користувачів, слотів та записів.
# Для виводу повертаємо звичайні словники, щоб не залежати від сесії.
from datetime import date

from sqlalchemy import select

from db import Session
from models import User, Slot, Booking


# ---------------- КОРИСТУВАЧІ ----------------
async def get_user(tg_id):
    async with Session() as s:
        return await s.scalar(select(User).where(User.tg_id == tg_id))


async def add_user(tg_id, full_name, role, subject="", department=""):
    async with Session() as s:
        user = User(tg_id=tg_id, full_name=full_name, role=role,
                    subject=subject, department=department)
        s.add(user)
        await s.commit()
        return user


async def get_teachers():
    # список викладачів для вибору студентом
    async with Session() as s:
        rows = await s.scalars(select(User).where(User.role == "teacher").order_by(User.full_name))
        result = []
        for u in rows:
            result.append({
                "tg_id": u.tg_id,
                "name": u.full_name,
                "subject": u.subject,
                "department": u.department,
            })
        return result


# ---------------- СЛОТИ ----------------
async def add_slot(teacher_tg_id, d, t, duration):
    async with Session() as s:
        slot = Slot(teacher_tg_id=teacher_tg_id, date=d, start_time=t, duration=duration)
        s.add(slot)
        await s.commit()
        return slot.id


async def add_slots_weekly(teacher_tg_id, d, t, duration, weeks):
    # створюємо кілька слотів: той самий час, але кожного наступного тижня
    from datetime import timedelta
    created = 0
    async with Session() as s:
        for i in range(weeks):
            slot = Slot(teacher_tg_id=teacher_tg_id, date=d + timedelta(weeks=i),
                        start_time=t, duration=duration)
            s.add(slot)
            created += 1
        await s.commit()
    return created


async def delete_slot(slot_id, teacher_tg_id):
    # видаляємо слот, тільки якщо він належить цьому викладачу і ще не зайнятий
    async with Session() as s:
        slot = await s.get(Slot, slot_id)
        if slot is None or slot.teacher_tg_id != teacher_tg_id or slot.is_booked:
            return False
        await s.delete(slot)
        await s.commit()
        return True


async def get_slot(slot_id):
    async with Session() as s:
        return await s.get(Slot, slot_id)


async def teacher_slots(teacher_tg_id):
    # усі слоти викладача (для розділу "Мої слоти")
    async with Session() as s:
        rows = await s.scalars(
            select(Slot).where(Slot.teacher_tg_id == teacher_tg_id)
            .order_by(Slot.date, Slot.start_time)
        )
        return [{"id": x.id, "date": x.date, "time": x.start_time,
                 "duration": x.duration, "booked": x.is_booked} for x in rows]


async def free_slots(teacher_tg_id):
    # лише вільні майбутні слоти (для запису студентом)
    async with Session() as s:
        rows = await s.scalars(
            select(Slot).where(
                Slot.teacher_tg_id == teacher_tg_id,
                Slot.is_booked == False,        # noqa
                Slot.date >= date.today(),
            ).order_by(Slot.date, Slot.start_time)
        )
        return [{"id": x.id, "date": x.date, "time": x.start_time,
                 "duration": x.duration} for x in rows]


# ---------------- ЗАПИСИ ----------------
async def create_booking(student_tg_id, slot_id):
    # повертає словник із даними запису або None, якщо слот зайнято
    async with Session() as s:
        slot = await s.get(Slot, slot_id)
        if slot is None or slot.is_booked:
            return None
        slot.is_booked = True
        booking = Booking(student_tg_id=student_tg_id, slot_id=slot_id)
        s.add(booking)
        await s.commit()
        await s.refresh(booking)
        return {"booking_id": booking.id, "slot_id": slot.id,
                "date": slot.date, "time": slot.start_time,
                "teacher_tg_id": slot.teacher_tg_id}


async def cancel_booking(booking_id, student_tg_id=None):
    # скасування запису (м'яке) + звільнення слота
    async with Session() as s:
        booking = await s.get(Booking, booking_id)
        if booking is None or booking.status != "active":
            return None
        if student_tg_id is not None and booking.student_tg_id != student_tg_id:
            return None
        booking.status = "cancelled"
        slot = await s.get(Slot, booking.slot_id)
        if slot is not None:
            slot.is_booked = False
        await s.commit()
        info = {"teacher_tg_id": slot.teacher_tg_id if slot else None,
                "date": slot.date if slot else None,
                "time": slot.start_time if slot else None}
        return info


async def student_bookings(student_tg_id):
    # активні записи студента разом з даними слота
    async with Session() as s:
        rows = await s.execute(
            select(Booking, Slot)
            .join(Slot, Booking.slot_id == Slot.id)
            .where(Booking.student_tg_id == student_tg_id, Booking.status == "active")
            .order_by(Slot.date, Slot.start_time)
        )
        result = []
        for booking, slot in rows.all():
            result.append({"booking_id": booking.id, "date": slot.date,
                           "time": slot.start_time, "teacher_tg_id": slot.teacher_tg_id})
        return result


async def get_booking_simple(booking_id):
    # дані запису для нагадування (студент + час консультації)
    async with Session() as s:
        booking = await s.get(Booking, booking_id)
        if booking is None or booking.status != "active":
            return None
        slot = await s.get(Slot, booking.slot_id)
        if slot is None:
            return None
        return {"student_tg_id": booking.student_tg_id,
                "date": slot.date, "time": slot.start_time}


async def slot_booking_student(slot_id):
    # хто записаний на конкретний слот (для викладача)
    async with Session() as s:
        b = await s.scalar(
            select(Booking).where(Booking.slot_id == slot_id, Booking.status == "active")
        )
        if b is None:
            return None
        student = await s.scalar(select(User).where(User.tg_id == b.student_tg_id))
        return student.full_name if student else "невідомо"


async def active_bookings():
    # використовується під час старту, щоб відновити нагадування
    async with Session() as s:
        rows = await s.execute(
            select(Booking, Slot)
            .join(Slot, Booking.slot_id == Slot.id)
            .where(Booking.status == "active")
        )
        result = []
        for booking, slot in rows.all():
            result.append({"booking_id": booking.id, "student_tg_id": booking.student_tg_id,
                           "date": slot.date, "time": slot.start_time})
        return result


# ---------------- СТАТИСТИКА ----------------
async def teacher_stats(teacher_tg_id):
    # рахуємо показники для конкретного викладача
    from datetime import datetime
    async with Session() as s:
        slots = list(await s.scalars(select(Slot).where(Slot.teacher_tg_id == teacher_tg_id)))
        total = len(slots)
        booked = sum(1 for x in slots if x.is_booked)
        free = total - booked
        # проведені = зайняті слоти, час яких уже минув
        now = datetime.now()
        conducted = 0
        for x in slots:
            if x.is_booked and datetime.combine(x.date, x.start_time) < now:
                conducted += 1
        # скасування на слотах цього викладача
        slot_ids = [x.id for x in slots]
        cancelled = 0
        if slot_ids:
            cancelled = len(list(await s.scalars(
                select(Booking).where(Booking.slot_id.in_(slot_ids),
                                      Booking.status == "cancelled")
            )))
        return {"total": total, "booked": booked, "free": free,
                "conducted": conducted, "cancelled": cancelled}


async def system_stats():
    # загальна статистика для адміністратора
    async with Session() as s:
        users = list(await s.scalars(select(User)))
        students = sum(1 for u in users if u.role == "student")
        teachers = sum(1 for u in users if u.role == "teacher")
        slots = len(list(await s.scalars(select(Slot))))
        active = len(list(await s.scalars(select(Booking).where(Booking.status == "active"))))
        total_b = len(list(await s.scalars(select(Booking))))
        return {"users": len(users), "students": students, "teachers": teachers,
                "slots": slots, "active_bookings": active, "total_bookings": total_b}


async def list_users():
    # список усіх користувачів для адміністратора
    async with Session() as s:
        rows = await s.scalars(select(User).order_by(User.role, User.full_name))
        return [{"name": u.full_name, "role": u.role, "subject": u.subject} for u in rows]


async def all_user_ids():
    # tg_id усіх користувачів (для розсилки)
    async with Session() as s:
        return list(await s.scalars(select(User.tg_id)))
