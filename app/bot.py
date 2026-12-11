import asyncio
import logging
import re
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from app.config import settings, validate_settings
from app.database import init_db, add_draft, get_draft, update_draft, set_status
from app.editor import generate_post, rewrite_post
from app.web_extract import extract_url_text

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
dp = Dispatcher()
edit_waiting: dict[int, int] = {}

def is_admin(event) -> bool:
    return bool(event.from_user and event.from_user.id == settings.admin_user_id)

def kb(draft_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Одобрить и опубликовать", callback_data=f"approve:{draft_id}")],
        [InlineKeyboardButton(text="✏️ Изменить текст", callback_data=f"edit:{draft_id}"),
         InlineKeyboardButton(text="🔄 Переписать", callback_data=f"rewrite:{draft_id}")],
        [InlineKeyboardButton(text="❌ Отклонить", callback_data=f"reject:{draft_id}")]
    ])

def chunks(text: str, limit: int = 3900):
    return [text[i:i + limit] for i in range(0, len(text), limit)] or [""]

async def send_long(message: Message, text: str, markup=None):
    pieces = chunks(text)
    for index, piece in enumerate(pieces):
        await message.answer(piece, reply_markup=markup if index == len(pieces) - 1 else None)

async def prepare_source(message: Message):
    parts = []
    media_bytes = None
    media_mime = None
    text = message.text or message.caption or ""
    if text:
        parts.append(text)
    if message.forward_origin:
        parts.append("[Материал переслан из Telegram. Не выдумывай ссылку на исходный пост.]")
    urls = re.findall(r"https?://\S+", text)
    for url in urls[:3]:
        parts.append(await asyncio.to_thread(extract_url_text, url.rstrip(".,)")))
    if message.photo:
        file = await message.bot.get_file(message.photo[-1].file_id)
        buffer = await message.bot.download_file(file.file_path)
        media_bytes = buffer.read()
        media_mime = "image/jpeg"
        parts.append("[Приложена фотография. Проанализируй её вместе с текстом.]")
    if message.video:
        if message.video.file_size and message.video.file_size > settings.max_video_bytes:
            parts.append("[Видео превышает установленный лимит. Попроси прислать описание или кадры.]")
        else:
            file = await message.bot.get_file(message.video.file_id)
            buffer = await message.bot.download_file(file.file_path)
            media_bytes = buffer.read()
            media_mime = message.video.mime_type or "video/mp4"
            parts.append("[Приложено видео. Проанализируй доступное визуальное содержание.]")
    return "\n\n".join(parts).strip(), media_bytes, media_mime

@dp.message(Command("start"))
async def start(message: Message):
    if not is_admin(message):
        return
    await message.answer("🍅 Привет! Я ИИ-редактор NTE Tomato News.\n\nПерешли новость, отправь ссылку, текст, фото или небольшое видео. Я подготовлю черновик и дождусь твоего одобрения.\n\nКоманды: /help, /style, /cancel")

@dp.message(Command("help"))
async def help_cmd(message: Message):
    if not is_admin(message):
        return
    await message.answer("1. Перешли новость или отправь ссылку/текст/фото/видео.\n2. Проверь черновик.\n3. Одобри, измени, перепиши или отклони.\n\nДля ручной правки нажми «Изменить текст» и следующим сообщением пришли полную версию. /cancel — отменить режим правки.")

@dp.message(Command("style"))
async def style_cmd(message: Message):
    if not is_admin(message):
        return
    await message.answer("🍅 Стиль NTE Tomato News:\n• дружелюбная информационная подача;\n• короткий заголовок с эмодзи;\n• длина по исходной новости, без воды;\n• короткие абзацы;\n• хештеги в формате 『 #тег 』;\n• фирменный блок в конце.\n\nПолный профиль хранится в app/editor.py.")

@dp.message(Command("cancel"))
async def cancel_cmd(message: Message):
    if not is_admin(message):
        return
    edit_waiting.pop(message.from_user.id, None)
    await message.answer("Режим редактирования отменён.")

@dp.callback_query(F.data.startswith("approve:"))
async def approve(callback: CallbackQuery):
    if not is_admin(callback):
        await callback.answer("Нет доступа.", show_alert=True)
        return
    draft_id = int(callback.data.split(":")[1])
    draft = get_draft(draft_id)
    if not draft or draft["user_id"] != callback.from_user.id or draft["status"] != "pending":
        await callback.answer("Черновик не найден или уже обработан.", show_alert=True)
        return
    if not settings.channel_id:
        await callback.answer("Сначала укажи CHANNEL_ID в .env.", show_alert=True)
        return
    public_text = draft["draft_text"].split("ПРОВЕРИТЬ ПЕРЕД ПУБЛИКАЦИЕЙ")[0].strip()
    try:
        await callback.bot.send_message(chat_id=settings.channel_id, text=public_text, disable_web_page_preview=False)
        set_status(draft_id, "published")
        await callback.message.edit_reply_markup(reply_markup=None)
        await callback.answer("Опубликовано!")
        await callback.message.answer(f"✅ Черновик #{draft_id} опубликован.")
    except Exception as exc:
        logging.exception("Publish failed")
        await callback.answer(f"Ошибка публикации: {type(exc).__name__}", show_alert=True)

@dp.callback_query(F.data.startswith("edit:"))
async def edit(callback: CallbackQuery):
    if not is_admin(callback):
        await callback.answer("Нет доступа.", show_alert=True)
        return
    draft_id = int(callback.data.split(":")[1])
    draft = get_draft(draft_id)
    if not draft or draft["user_id"] != callback.from_user.id or draft["status"] != "pending":
        await callback.answer("Черновик не найден.", show_alert=True)
        return
    edit_waiting[callback.from_user.id] = draft_id
    await callback.answer()
    await callback.message.answer("Пришли следующим сообщением полный исправленный текст. Для отмены — /cancel.")

@dp.callback_query(F.data.startswith("rewrite:"))
async def rewrite(callback: CallbackQuery):
    if not is_admin(callback):
        await callback.answer("Нет доступа.", show_alert=True)
        return
    draft_id = int(callback.data.split(":")[1])
    draft = get_draft(draft_id)
    if not draft or draft["user_id"] != callback.from_user.id or draft["status"] != "pending":
        await callback.answer("Черновик не найден.", show_alert=True)
        return
    await callback.answer("Переписываю…")
    try:
        revised = await asyncio.to_thread(rewrite_post, draft["draft_text"], "Улучши текст, сохрани стиль и факты. Сделай подачу более живой и ясной.")
        update_draft(draft_id, revised)
        await callback.message.answer(f"🔄 Обновлённый черновик #{draft_id}:\n\n{revised}", reply_markup=kb(draft_id))
    except Exception as exc:
        logging.exception("Rewrite failed")
        await callback.message.answer(f"Не удалось переписать: {type(exc).__name__}. Проверь лимиты Gemini и логи сервера.")

@dp.callback_query(F.data.startswith("reject:"))
async def reject(callback: CallbackQuery):
    if not is_admin(callback):
        await callback.answer("Нет доступа.", show_alert=True)
        return
    draft_id = int(callback.data.split(":")[1])
    draft = get_draft(draft_id)
    if not draft or draft["user_id"] != callback.from_user.id or draft["status"] != "pending":
        await callback.answer("Черновик не найден.", show_alert=True)
        return
    set_status(draft_id, "rejected")
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.answer("Черновик отклонён.")

@dp.message()
async def incoming(message: Message):
    if not is_admin(message):
        return
    user_id = message.from_user.id
    if user_id in edit_waiting:
        draft_id = edit_waiting.pop(user_id)
        text = message.text or message.caption or ""
        if not text:
            await message.answer("Пришли исправленный текст обычным текстовым сообщением.")
            return
        update_draft(draft_id, text)
        await message.answer(f"✏️ Сохранена версия черновика #{draft_id}:\n\n{text}", reply_markup=kb(draft_id))
        return
    status = await message.answer("🍅 Приняла материал. Анализирую…")
    try:
        source, media_bytes, media_mime = await prepare_source(message)
        if not source and not media_bytes:
            await status.edit_text("Не вижу текста или поддерживаемого вложения. Пришли новость, ссылку, текст, фото или видео.")
            return
        draft_text = await asyncio.to_thread(generate_post, source, media_bytes, media_mime)
        draft_id = add_draft(user_id, source or "[Медиа без подписи]", draft_text)
        await status.edit_text(f"✅ Черновик #{draft_id} готов. Проверь текст и служебные замечания.")
        await send_long(message, draft_text, kb(draft_id))
    except Exception as exc:
        logging.exception("Generation failed")
        await status.edit_text("Не удалось подготовить публикацию.\n"
                               f"Тип ошибки: {type(exc).__name__}.\n"
                               "Проверь API-ключ, доступность модели, бесплатные лимиты и логи сервера.")

async def main():
    validate_settings()
    init_db()
    bot = Bot(settings.bot_token)
    logging.info("NTE Tomato AI Editor is starting")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
