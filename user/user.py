import html
import asyncio
from contextlib import suppress

from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery, FSInputFile
from aiogram.exceptions import TelegramBadRequest

from db.database import add_user
from cervis.search import search_tracks, download_track, animate_status
from user.user_kb import build_page_keyboard
from db.database import add_user, get_music_caption

user_router = Router()
SEARCH_CACHE = {}


@user_router.message(CommandStart())
async def cmd_start(message: Message):
    await add_user(message.from_user.id, message.from_user.username, message.from_user.first_name)
    await message.answer(
        "👋 <b>Привет!</b> Я музыкальный бот.\n\n"
        "Отправь название трека или имя исполнителя, чтобы начать поиск!",
        parse_mode="HTML"
    )


@user_router.message(F.text)
async def handle_search_text(message: Message):
    query = message.text.strip()
    safe_query = html.escape(query)

    status_msg = await message.answer(f"🔍 Ищу <b>{safe_query}</b> .", parse_mode="HTML")

    anim_task = asyncio.create_task(
        animate_status(status_msg, f"🔍 Ищу <b>{safe_query}</b>")
    )

    try:
        tracks = await asyncio.to_thread(search_tracks, query)
    finally:
        anim_task.cancel()
        with suppress(asyncio.CancelledError):
            await anim_task

    if not tracks:
        await status_msg.edit_text("😔 По вашему запросу ничего не найдено.")
        return

    SEARCH_CACHE[message.chat.id] = {"tracks": tracks, "query": query}
    keyboard = build_page_keyboard(tracks, page=0)
    await status_msg.edit_text(
        f"🎶 Результаты по запросу: <b>{safe_query}</b>\nВыберите трек для загрузки:",
        parse_mode="HTML",
        reply_markup=keyboard
    )


@user_router.callback_query(F.data.startswith("page_"))
async def handle_pagination(callback: CallbackQuery):
    chat_id = callback.message.chat.id
    target_page = int(callback.data.split("_")[1])

    user_data = SEARCH_CACHE.get(chat_id)
    if not user_data:
        await callback.answer("⚠️ Поиск устарел, введите запрос заново.", show_alert=True)
        return

    tracks = user_data["tracks"]
    keyboard = build_page_keyboard(tracks, page=target_page)

    with suppress(TelegramBadRequest):
        await callback.message.edit_text(
            f"🎶 Результаты по запросу: <b>{html.escape(user_data['query'])}</b>\nВыберите трек для загрузки:",
            parse_mode="HTML",
            reply_markup=keyboard
        )
    await callback.answer()


@user_router.callback_query(F.data == "noop")
async def handle_noop(callback: CallbackQuery):
    await callback.answer()


@user_router.callback_query(F.data.startswith("play_"))
async def handle_download(callback: CallbackQuery):
    chat_id = callback.message.chat.id
    idx = int(callback.data.split("_")[1])

    user_data = SEARCH_CACHE.get(chat_id)
    if not user_data or idx >= len(user_data["tracks"]):
        await callback.answer("⚠️ Сессия устарела, повторите поиск.")
        return

    chosen_track = user_data["tracks"][idx]
    safe_title = html.escape(chosen_track['title'])

    await callback.answer()
    with suppress(TelegramBadRequest):
        await callback.message.edit_text(f"⏳ Скачиваю <b>{safe_title}</b> .", parse_mode="HTML")

    anim_download = asyncio.create_task(
        animate_status(callback.message, f"⏳ Скачиваю <b>{safe_title}</b>")
    )

    try:
        track_data = await asyncio.to_thread(download_track, chosen_track['url'])
    finally:
        anim_download.cancel()
        with suppress(asyncio.CancelledError):
            await anim_download

    if track_data == "DRM_ERROR":
        await callback.message.edit_text(
            f"🔒 Трек <b>{safe_title}</b> защищен DRM.\nВыберите другой вариант из списка.",
            parse_mode="HTML"
        )
        return

    if not track_data or not track_data["path"].exists():
        await callback.message.edit_text("❌ Не удалось скачать файл. Попробуйте другой вариант.")
        return

    file_path = track_data["path"]

    with suppress(TelegramBadRequest):
        await callback.message.edit_text("🚀 Отправляю трек в Telegram .", parse_mode="HTML")

    anim_send = asyncio.create_task(
        animate_status(callback.message, "🚀 Отправляю трек в Telegram")
    )

    try:
        # Получаем актуальную подпись из БД
        caption_text = await get_music_caption()

        audio = FSInputFile(file_path, filename=f"{track_data['title']}.mp3")
        await callback.message.answer_audio(
            audio=audio,
            title=track_data["title"],
            performer=track_data["performer"],
            duration=track_data["duration"],
            caption=caption_text,
            parse_mode="HTML"
        )
        await callback.message.delete()
    except Exception as e:
        await callback.message.edit_text(f"❌ Ошибка отправки: {e}")
    finally:
        anim_send.cancel()
        with suppress(asyncio.CancelledError):
            await anim_send
        file_path.unlink(missing_ok=True)