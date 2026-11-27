import asyncio
from pathlib import Path
from contextlib import suppress
from aiogram.types import Message
from aiogram.exceptions import TelegramBadRequest
import yt_dlp

BASE_DIR = Path(__file__).resolve().parent.parent
DOWNLOADS_DIR = BASE_DIR / "downloads"
DOWNLOADS_DIR.mkdir(exist_ok=True)


# Заглушка для логгера yt-dlp, чтобы консоль оставалась абсолютно чистой
class SilentLogger:
    def debug(self, msg):
        pass

    def info(self, msg):
        pass

    def warning(self, msg):
        pass

    def error(self, msg):
        pass


async def animate_status(message: Message, base_text: str):
    """Аниматор точек: .. -> ... -> . с интервалом 0.45с."""
    dots_sequence = ["..", "...", "."]
    idx = 0
    try:
        while True:
            await asyncio.sleep(0.45)
            with suppress(TelegramBadRequest):
                await message.edit_text(f"{base_text} {dots_sequence[idx]}", parse_mode="HTML")
            idx = (idx + 1) % len(dots_sequence)
    except asyncio.CancelledError:
        pass


def search_tracks(query: str) -> list[dict]:
    """Ищет до 15 треков без лишнего вывода в консоль."""
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'noprogress': True,
        'logger': SilentLogger(),
        'extract_flat': True,
        'skip_download': True,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        try:
            info = ydl.extract_info(f"scsearch15:{query}", download=False)
            results = []
            entries = info.get('entries', []) if info else []

            for entry in entries:
                if not entry or entry.get('policy') in ['SNIP', 'BLOCK']:
                    continue

                duration = entry.get('duration') or 0
                if duration > 600 or duration < 10:
                    continue

                results.append({
                    'url': entry.get('url'),
                    'title': entry.get('title', 'Без названия')[:45],
                    'duration': duration,
                    'uploader': entry.get('uploader', 'Неизвестный исполнитель')
                })

            return results
        except Exception:
            return []


def download_track(track_url: str) -> dict | str | None:
    """Скачивает аудиопоток без вывода прогресса в консоль."""
    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': str(DOWNLOADS_DIR / '%(id)s.%(ext)s'),
        'quiet': True,
        'no_warnings': True,
        'noprogress': True,
        'no_color': True,
        'logger': SilentLogger(),
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        try:
            info = ydl.extract_info(track_url, download=True)
            track_id = info.get('id')
            ext = info.get('ext', 'mp3')
            file_path = DOWNLOADS_DIR / f"{track_id}.{ext}"

            if not file_path.exists():
                for f in DOWNLOADS_DIR.glob(f"{track_id}.*"):
                    file_path = f
                    break

            return {
                "path": file_path,
                "title": info.get('title', 'Track'),
                "performer": info.get('uploader', 'Artist'),
                "duration": int(info.get('duration', 0))
            }
        except Exception as e:
            if "DRM protected" in str(e):
                return "DRM_ERROR"
            return None