import os
import html
from pathlib import Path
from dotenv import load_dotenv

from aiogram import Router, F, Bot
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from db.database import (
    get_total_users,
    get_all_user_ids,
    get_music_caption,
    set_music_caption
)
from admin.admin_kb import admin_panel_kb, caption_manage_kb, cancel_kb

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(dotenv_path=BASE_DIR / ".env")

admin_router = Router()
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))


class AdminStates(StatesGroup):
    waiting_for_broadcast = State()
    waiting_for_caption = State()

@admin_router.message(Command("adm"), F.from_user.id == ADMIN_ID)
@admin_router.message(Command("admin"), F.from_user.id == ADMIN_ID)
async def admin_panel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("👑 <b>Панель администратора:</b>", reply_markup=admin_panel_kb(), parse_mode="HTML")


@admin_router.callback_query(F.data == "admin_back_main", F.from_user.id == ADMIN_ID)
async def back_to_main_menu(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("👑 <b>Панель администратора:</b>", reply_markup=admin_panel_kb(), parse_mode="HTML")
    await callback.answer()


@admin_router.callback_query(F.data == "admin_stats", F.from_user.id == ADMIN_ID)
async def show_stats(callback: CallbackQuery):
    total = await get_total_users()
    await callback.message.edit_text(
        f"📊 <b>Пользователей в базе:</b> {total}",
        reply_markup=admin_panel_kb(),
        parse_mode="HTML"
    )
    await callback.answer()


# --- Меню подписи к музыке ---
@admin_router.callback_query(F.data == "admin_caption_menu", F.from_user.id == ADMIN_ID)
async def caption_menu(callback: CallbackQuery):
    current = await get_music_caption()
    caption_preview = current if current else "<i>(подпись отсутствует)</i>"
    
    text = (
        "📝 <b>Управление подписью к музыке</b>\n\n"
        f"Текущая подпись:\n{caption_preview}\n\n"
        "💡 Поддерживаются HTML-ссылки, например:\n"
        "<code>&lt;a href=\"https://t.me/your_bot\"&gt;Найти любимую музыку 🎧&lt;/a&gt;</code>"
    )
    await callback.message.edit_text(text, reply_markup=caption_manage_kb(), parse_mode="HTML")
    await callback.answer()


@admin_router.callback_query(F.data == "admin_edit_caption", F.from_user.id == ADMIN_ID)
async def ask_new_caption(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AdminStates.waiting_for_caption)
    await callback.message.edit_text(
        "✍️ Отправьте новый текст подписи.\n\n"
        "Пример со ссылкой:\n"
        "<code>&lt;a href=\"https://t.me/ваш_бот\"&gt;Найти любимую музыку 🎧&lt;/a&gt;</code>",
        reply_markup=cancel_kb(),
        parse_mode="HTML"
    )
    await callback.answer()


@admin_router.message(AdminStates.waiting_for_caption, F.from_user.id == ADMIN_ID)
async def save_new_caption(message: Message, state: FSMContext):
    new_caption = message.html_text.strip()
    
    # Проверка разметки
    try:
        await message.answer(f"✅ Подпись успешно сохранена!\n\nПредпросмотр:\n{new_caption}", parse_mode="HTML")
        await set_music_caption(new_caption)
        await state.clear()
        await message.answer("👑 <b>Панель администратора:</b>", reply_markup=admin_panel_kb(), parse_mode="HTML")
    except Exception as e:
        await message.answer(
            f"❌ Ошибка в HTML-разметке: <code>{html.escape(str(e))}</code>\n"
            f"Попробуйте ещё раз:",
            reply_markup=cancel_kb(),
            parse_mode="HTML"
        )


@admin_router.callback_query(F.data == "admin_delete_caption", F.from_user.id == ADMIN_ID)
async def remove_caption(callback: CallbackQuery):
    await set_music_caption(None)
    await callback.answer("Подпись удалена!", show_alert=True)
    await caption_menu(callback)


@admin_router.callback_query(F.data == "admin_cancel", F.from_user.id == ADMIN_ID)
async def cancel_action(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("❌ Действие отменено.", reply_markup=admin_panel_kb())
    await callback.answer()


# --- Рассылка ---
@admin_router.callback_query(F.data == "admin_broadcast", F.from_user.id == ADMIN_ID)
async def start_broadcast(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AdminStates.waiting_for_broadcast)
    await callback.message.edit_text("✍️ Введите текст рассылки:", reply_markup=cancel_kb())
    await callback.answer()


@admin_router.message(AdminStates.waiting_for_broadcast, F.from_user.id == ADMIN_ID)
async def do_broadcast(message: Message, state: FSMContext, bot: Bot):
    user_ids = await get_all_user_ids()
    sent_count = 0

    for uid in user_ids:
        try:
            await bot.send_message(uid, message.html_text, parse_mode="HTML")
            sent_count += 1
        except Exception:
            pass

    await state.clear()
    await message.answer(
        f"✅ Рассылка завершена!\nДоставлено: {sent_count}/{len(user_ids)}",
        reply_markup=admin_panel_kb()
    )