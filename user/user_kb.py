import math
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

PAGE_SIZE = 5


def build_page_keyboard(tracks: list[dict], page: int) -> InlineKeyboardMarkup:
    total_tracks = len(tracks)
    total_pages = math.ceil(total_tracks / PAGE_SIZE)

    start_idx = page * PAGE_SIZE
    end_idx = min(start_idx + PAGE_SIZE, total_tracks)

    buttons = []
    for idx in range(start_idx, end_idx):
        track = tracks[idx]
        mins = int(track['duration'] // 60)
        secs = int(track['duration'] % 60)
        dur_str = f" ({mins}:{secs:02d})" if track['duration'] else ""
        btn_text = f"▶️ {track['title']}{dur_str}"
        buttons.append([InlineKeyboardButton(text=btn_text, callback_data=f"play_{idx}")])

    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"page_{page - 1}"))
    nav_row.append(InlineKeyboardButton(text=f"📄 {page + 1}/{total_pages}", callback_data="noop"))
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton(text="Вперед ➡️", callback_data=f"page_{page + 1}"))

    buttons.append(nav_row)
    return InlineKeyboardMarkup(inline_keyboard=buttons)