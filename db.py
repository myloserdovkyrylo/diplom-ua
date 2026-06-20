# Підключення до бази даних та створення таблиць.
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from config import settings
from models import Base

# двигун та фабрика сесій
engine = create_async_engine(settings.DB_URL, echo=False)
Session = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def init_db():
    # створюємо всі таблиці, якщо їх ще немає
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
