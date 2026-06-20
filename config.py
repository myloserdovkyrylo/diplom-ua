# Налаштування бота. Зчитуються зі змінних оточення (.env файл).
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # токен, отриманий у @BotFather
    BOT_TOKEN: str
    # шлях до бази даних SQLite
    DB_URL: str = "sqlite+aiosqlite:///consult.db"
    # за скільки годин до консультації слати нагадування
    REMIND_BEFORE_DAY: int = 24
    REMIND_BEFORE_HOUR: int = 1
    # часовий пояс для планувальника
    TIMEZONE: str = "Europe/Kyiv"
    # tg_id адміністраторів через кому, напр. "123456789,987654321"
    ADMIN_IDS: str = ""

    def admin_ids(self) -> list[int]:
        # перетворюємо рядок "1,2,3" на список чисел
        return [int(x) for x in self.ADMIN_IDS.split(",") if x.strip().isdigit()]


settings = Settings()
