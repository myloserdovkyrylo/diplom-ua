# Опис таблиць бази даних за допомогою SQLAlchemy ORM.
from datetime import datetime, date, time

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


# Користувач бота (студент або викладач)
class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    tg_id: Mapped[int] = mapped_column(unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120))
    role: Mapped[str] = mapped_column(String(10))  # "student" або "teacher"
    # ці поля заповнюються лише для викладача
    subject: Mapped[str] = mapped_column(String(120), default="")
    department: Mapped[str] = mapped_column(String(120), default="")
    created_at: Mapped[datetime] = mapped_column(default=datetime.now)


# Часовий слот консультації, який створює викладач
class Slot(Base):
    __tablename__ = "slots"

    id: Mapped[int] = mapped_column(primary_key=True)
    teacher_tg_id: Mapped[int] = mapped_column(index=True)
    date: Mapped[date]
    start_time: Mapped[time]
    duration: Mapped[int] = mapped_column(default=30)  # тривалість, хвилини
    is_booked: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(default=datetime.now)


# Запис студента на консультацію
class Booking(Base):
    __tablename__ = "bookings"

    id: Mapped[int] = mapped_column(primary_key=True)
    student_tg_id: Mapped[int] = mapped_column(index=True)
    slot_id: Mapped[int] = mapped_column(ForeignKey("slots.id"))
    status: Mapped[str] = mapped_column(String(12), default="active")  # active / cancelled
    created_at: Mapped[datetime] = mapped_column(default=datetime.now)
