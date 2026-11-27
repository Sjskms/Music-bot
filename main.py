import os
import asyncio
from pathlib import Path
from dotenv import load_dotenv

from aiogram import Bot, Dispatcher
from db.database import init_db
from user.user import user_router
from admin.admin import admin_router

# Находим папку, в которой физически лежит main.py
BASE_DIR = Path(__file__).resolve().parent

# Загружаем .env строго по абсолютному пути к нему
load_dotenv(dotenv_path=BASE_DIR / ".env")

BOT_TOKEN = os.getenv("BOT_TOKEN")


async def main():
    if not BOT_TOKEN:
        # Дополнительная информативная подсказка, если файл все еще не виден
        env_file = BASE_DIR / ".env"
        raise ValueError(
            f"BOT_TOKEN не найден!\n"
            f"Убедитесь, что файл существует именно здесь:\n{env_file}\n"
            f"И что внутри написана строка:\nBOT_TOKEN=ваш_токен"
        )

    # Инициализируем базу данных
    await init_db()

    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()

    # Подключаем роутеры
    dp.include_router(admin_router)
    dp.include_router(user_router)

    print("Бот успешно запущен в модульной структуре!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())