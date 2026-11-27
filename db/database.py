import aiosqlite
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "db.db"


async def init_db():
    """Инициализация таблиц базы данных."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT
            )
        """)
        # Устанавливаем дефолтную подпись, если ещё нет
        await db.execute("""
            INSERT OR IGNORE INTO settings (key, value)
            VALUES ('music_caption', 'Найти любимую музыку 🎧')
        """)
        await db.commit()


async def add_user(user_id: int, username: str | None, first_name: str | None):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO users (user_id, username, first_name) VALUES (?, ?, ?)",
            (user_id, username, first_name)
        )
        await db.commit()


async def get_total_users() -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM users") as cursor:
            row = await cursor.fetchone()
            return row[0] if row else 0


async def get_all_user_ids() -> list[int]:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT user_id FROM users") as cursor:
            rows = await cursor.fetchall()
            return [row[0] for row in rows]


async def get_music_caption() -> str | None:
    """Получает текущую подпись для аудиофайлов."""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT value FROM settings WHERE key = 'music_caption'") as cursor:
            row = await cursor.fetchone()
            return row[0] if row and row[0] else None


async def set_music_caption(text: str | None):
    """Обновляет подпись (или удаляет, если передан None)."""
    async with aiosqlite.connect(DB_PATH) as db:
        if text:
            await db.execute(
                "INSERT INTO settings (key, value) VALUES ('music_caption', ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (text,)
            )
        else:
            await db.execute("DELETE FROM settings WHERE key = 'music_caption'")
        await db.commit()