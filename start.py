from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from bot.db import Database
from bot.i18n import t

router = Router(name="start")


def _lang_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🇺🇿 O‘zbekcha", callback_data="lang:uz"),
                InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang:ru"),
                InlineKeyboardButton(text="🇬🇧 English", callback_data="lang:en"),
            ]
        ]
    )


@router.message(CommandStart())
async def cmd_start(message: Message, db: Database) -> None:
    user = message.from_user
    if user:
        await db.upsert_user(user.id, user.username or "", user.full_name or "")
        lang = await db.get_user_lang(user.id)
    else:
        lang = "uz"
    await message.answer(t(lang, "welcome"), parse_mode="HTML")


@router.message(Command("help"))
async def cmd_help(message: Message, db: Database) -> None:
    lang = await db.get_user_lang(message.from_user.id) if message.from_user else "uz"
    await message.answer(t(lang, "welcome"), parse_mode="HTML")


@router.message(Command("lang"))
async def cmd_lang(message: Message, db: Database) -> None:
    lang = await db.get_user_lang(message.from_user.id) if message.from_user else "uz"
    await message.answer(t(lang, "lang_choose"), reply_markup=_lang_keyboard())


@router.callback_query(F.data.startswith("lang:"))
async def cb_set_lang(callback: CallbackQuery, db: Database) -> None:
    lang = callback.data.split(":", 1)[1]
    if lang not in {"uz", "ru", "en"}:
        lang = "uz"
    await db.set_user_lang(callback.from_user.id, lang)
    await callback.answer()
    if callback.message:
        await callback.message.edit_text(t(lang, "lang_saved"))


@router.message(Command("saved"))
async def cmd_saved(message: Message, db: Database) -> None:
    if not message.from_user:
        return
    lang = await db.get_user_lang(message.from_user.id)
    items = await db.list_saved(message.from_user.id, limit=15)
    if not items:
        await message.answer(t(lang, "saved_empty"), parse_mode="HTML")
        return

    rows: list[list[InlineKeyboardButton]] = []
    for item in items:
        icon = "🎵" if item.media_type == "audio" else ("🎬" if item.media_type == "video" else "🖼")
        label = f"{icon} {item.performer + ' - ' if item.performer else ''}{item.title or 'Media'}"[:52]
        rows.append(
            [
                InlineKeyboardButton(text=label, callback_data=f"save:open:{item.id}"),
                InlineKeyboardButton(text="🗑", callback_data=f"save:del:{item.id}"),
            ]
        )

    await message.answer(
        t(lang, "saved_header"),
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
    )


@router.callback_query(F.data.startswith("save:add:"))
async def cb_save_add(callback: CallbackQuery, db: Database) -> None:
    token = callback.data.split(":", 2)[2]
    lang = await db.get_user_lang(callback.from_user.id)
    payload = await db.get_payload(token)
    if not payload:
        await callback.answer("Expired", show_alert=True)
        return

    await db.save_item(
        user_id=callback.from_user.id,
        media_type=payload.get("media_type", "video"),
        file_id=payload.get("file_id", ""),
        title=payload.get("title", ""),
        performer=payload.get("performer", ""),
        source_url=payload.get("source_url", ""),
    )
    await callback.answer(t(lang, "saved_ok"), show_alert=False)


@router.callback_query(F.data.startswith("save:open:"))
async def cb_save_open(callback: CallbackQuery, db: Database) -> None:
    item_id = int(callback.data.split(":", 2)[2])
    item = await db.get_saved_item(callback.from_user.id, item_id)
    if not item or not callback.message:
        await callback.answer("Not found", show_alert=True)
        return

    await callback.answer()
    caption = f"⭐ {item.performer + ' - ' if item.performer else ''}{item.title}".strip()
    if item.media_type == "audio":
        await callback.message.answer_audio(
            audio=item.file_id,
            title=item.title or None,
            performer=item.performer or None,
            caption=caption[:1000],
        )
    elif item.media_type == "video":
        await callback.message.answer_video(video=item.file_id, caption=caption[:1000])
    else:
        await callback.message.answer_photo(photo=item.file_id, caption=caption[:1000])


@router.callback_query(F.data.startswith("save:del:"))
async def cb_save_del(callback: CallbackQuery, db: Database) -> None:
    item_id = int(callback.data.split(":", 2)[2])
    lang = await db.get_user_lang(callback.from_user.id)
    await db.delete_saved_item(callback.from_user.id, item_id)
    await callback.answer(t(lang, "deleted_ok"))

    items = await db.list_saved(callback.from_user.id, limit=15)
    if not callback.message:
        return
    if not items:
        await callback.message.edit_text(t(lang, "saved_empty"), parse_mode="HTML")
        return

    rows: list[list[InlineKeyboardButton]] = []
    for item in items:
        icon = "🎵" if item.media_type == "audio" else ("🎬" if item.media_type == "video" else "🖼")
        label = f"{icon} {item.performer + ' - ' if item.performer else ''}{item.title or 'Media'}"[:52]
        rows.append(
            [
                InlineKeyboardButton(text=label, callback_data=f"save:open:{item.id}"),
                InlineKeyboardButton(text="🗑", callback_data=f"save:del:{item.id}"),
            ]
        )
    await callback.message.edit_reply_markup(reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
