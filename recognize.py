from __future__ import annotations

import html
import shutil
import uuid
from pathlib import Path

from aiogram import Bot, F, Router
from aiogram.enums import ChatType
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message

from bot.config import Config
from bot.db import Database
from bot.i18n import t
from bot.services.downloader import search_music
from bot.services.recognizer import recognize_from_media

router = Router(name="recognize")


@router.message(
    F.chat.type == ChatType.PRIVATE,
    F.video | F.video_note | F.voice | F.audio,
)
async def handle_media_recognition(
    message: Message,
    bot: Bot,
    db: Database,
    config: Config,
) -> None:
    user = message.from_user
    if user:
        await db.upsert_user(user.id, user.username or "", user.full_name or "")
        lang = await db.get_user_lang(user.id)
    else:
        lang = "uz"

    media_obj = message.video or message.video_note or message.voice or message.audio
    if not media_obj:
        return

    # Standard Telegram Bot API allows downloading files up to 20 MB from Telegram servers
    if (media_obj.file_size or 0) > 20 * 1024 * 1024:
        await message.reply(t(lang, "too_large", max_mb=20))
        return

    status = await message.reply(t(lang, "recognizing"))
    work_dir = config.temp_dir / uuid.uuid4().hex
    work_dir.mkdir(parents=True, exist_ok=True)
    try:
        tg_file = await bot.get_file(media_obj.file_id)
        if not tg_file.file_path:
            await status.edit_text(t(lang, "song_not_found"))
            return

        ext = Path(tg_file.file_path).suffix or ".mp4"
        local_path = work_dir / f"input{ext}"
        await bot.download_file(tg_file.file_path, destination=local_path)

        track = await recognize_from_media(local_path, work_dir / "shazam")
        if not track:
            await status.edit_text(t(lang, "song_not_found"))
            return

        matches = await search_music(track.search_query, limit=3)
        buttons: list[list[InlineKeyboardButton]] = []
        if matches:
            top = matches[0]
            dl_token = await db.put_payload(
                {"url": top.url, "title": track.title, "performer": track.artist}
            )
            buttons.append(
                [
                    InlineKeyboardButton(
                        text=t(lang, "btn_download_full"),
                        callback_data=f"mus:dl:{dl_token}",
                    )
                ]
            )
        if track.shazam_url:
            buttons.append([InlineKeyboardButton(text="🔗 Shazam", url=track.shazam_url)])

        caption = t(
            lang,
            "song_found",
            title=html.escape(track.title),
            artist=html.escape(track.artist or "Unknown"),
        )
        kb = InlineKeyboardMarkup(inline_keyboard=buttons) if buttons else None

        await status.delete()
        if track.cover_url:
            await message.reply_photo(
                photo=track.cover_url, caption=caption, parse_mode="HTML", reply_markup=kb
            )
        else:
            await message.reply(caption, parse_mode="HTML", reply_markup=kb)
    except Exception as exc:
        await status.edit_text(t(lang, "error", error=html.escape(str(exc)[:220])))
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)
