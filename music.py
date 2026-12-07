from __future__ import annotations

import html
import shutil
import uuid

from aiogram import Bot, F, Router
from aiogram.enums import ChatType
from aiogram.types import (
    CallbackQuery,
    FSInputFile,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InlineQuery,
    InlineQueryResultArticle,
    InputTextMessageContent,
    Message,
)

from bot.config import Config
from bot.db import Database
from bot.handlers.links import _build_audio_keyboard, _send_audio_from_url
from bot.i18n import t
from bot.services.downloader import search_music
from bot.utils.ffmpeg import AudioEffect, apply_audio_effect
from bot.utils.links import detect_supported_link, format_duration

router = Router(name="music")

EFFECT_LABELS: dict[AudioEffect, str] = {
    "slowed": "Slowed + Reverb",
    "bass": "Bass Boosted",
    "speedup": "Speed Up",
}


@router.message(
    F.chat.type == ChatType.PRIVATE,
    F.text,
    ~F.text.startswith("/"),
    F.text.func(lambda txt: detect_supported_link(txt) is None),
)
async def handle_music_search(message: Message, db: Database) -> None:
    user = message.from_user
    if user:
        await db.upsert_user(user.id, user.username or "", user.full_name or "")
        lang = await db.get_user_lang(user.id)
    else:
        lang = "uz"

    query = (message.text or "").strip()
    if len(query) < 2:
        return

    status = await message.reply(t(lang, "searching"))
    try:
        results = await search_music(query, limit=8)
        if not results:
            await status.edit_text(t(lang, "no_results"))
            return

        rows: list[list[InlineKeyboardButton]] = []
        for idx, item in enumerate(results, start=1):
            token = await db.put_payload(
                {"url": item.url, "title": item.title, "performer": item.uploader}
            )
            dur = format_duration(item.duration)
            label = f"{idx}. {item.title[:38]} [{dur}]"
            rows.append([InlineKeyboardButton(text=label, callback_data=f"mus:dl:{token}")])

        await status.edit_text(
            t(lang, "search_results", query=html.escape(query[:80])),
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
        )
    except Exception as exc:
        await status.edit_text(t(lang, "error", error=html.escape(str(exc)[:220])))


@router.callback_query(F.data.startswith("mus:dl:"))
async def cb_music_download(callback: CallbackQuery, db: Database, config: Config) -> None:
    token = callback.data.split(":", 2)[2]
    lang = await db.get_user_lang(callback.from_user.id)
    payload = await db.get_payload(token)
    if not payload or not callback.message:
        await callback.answer("Expired", show_alert=True)
        return

    await callback.answer()
    await _send_audio_from_url(
        callback.message,
        callback.from_user.id,
        payload["url"],
        db,
        config,
        lang,
        "music_search",
    )


@router.callback_query(F.data.startswith("fx:"))
async def cb_audio_effect(
    callback: CallbackQuery,
    bot: Bot,
    db: Database,
    config: Config,
) -> None:
    _, effect_raw, token = callback.data.split(":", 2)
    if effect_raw not in ("slowed", "bass", "speedup"):
        await callback.answer("Unknown effect", show_alert=True)
        return
    effect: AudioEffect = effect_raw  # type: ignore[assignment]

    lang = await db.get_user_lang(callback.from_user.id)
    payload = await db.get_payload(token)
    if not payload or not callback.message:
        await callback.answer("Expired", show_alert=True)
        return

    file_id = payload.get("file_id", "")
    title = payload.get("title") or "Track"
    performer = payload.get("performer") or ""
    source_url = payload.get("source_url") or ""
    effect_label = EFFECT_LABELS[effect]
    new_title = f"{title} ({effect_label})"

    await callback.answer()

    cache_key = db.make_cache_key(f"fx_{effect}", source_url or file_id)
    cached = await db.get_cache(cache_key)
    if cached and cached.media_type == "audio":
        save_token = await db.put_payload(
            {
                "media_type": "audio",
                "file_id": cached.file_id,
                "title": new_title,
                "performer": performer,
                "source_url": source_url,
            }
        )
        await callback.message.answer_audio(
            audio=cached.file_id,
            title=new_title,
            performer=performer or None,
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [
                        InlineKeyboardButton(
                            text=t(lang, "btn_save"), callback_data=f"save:add:{save_token}"
                        )
                    ]
                ]
            ),
        )
        return

    status = await callback.message.answer(t(lang, "applying_effect"))
    work_dir = config.temp_dir / uuid.uuid4().hex
    work_dir.mkdir(parents=True, exist_ok=True)
    try:
        tg_file = await bot.get_file(file_id)
        if not tg_file.file_path:
            raise RuntimeError("Could not download audio from Telegram.")
        in_path = work_dir / "original.mp3"
        out_path = work_dir / f"effect_{effect}.mp3"
        await bot.download_file(tg_file.file_path, destination=in_path)

        await apply_audio_effect(in_path, out_path, effect)
        sent = await callback.message.answer_audio(
            audio=FSInputFile(out_path),
            title=new_title,
            performer=performer or None,
        )
        if sent.audio:
            await db.set_cache(cache_key, "audio", sent.audio.file_id, new_title, performer)
            save_token = await db.put_payload(
                {
                    "media_type": "audio",
                    "file_id": sent.audio.file_id,
                    "title": new_title,
                    "performer": performer,
                    "source_url": source_url,
                }
            )
            await sent.edit_reply_markup(
                reply_markup=InlineKeyboardMarkup(
                    inline_keyboard=[
                        [
                            InlineKeyboardButton(
                                text=t(lang, "btn_save"), callback_data=f"save:add:{save_token}"
                            )
                        ]
                    ]
                )
            )
        await db.log_download(callback.from_user.id, "effect", effect)
        await status.delete()
    except Exception as exc:
        await status.edit_text(t(lang, "error", error=html.escape(str(exc)[:220])))
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


@router.inline_query()
async def handle_inline_music(inline_query: InlineQuery, bot: Bot) -> None:
    query = inline_query.query.strip()
    if len(query) < 2:
        await inline_query.answer([], cache_time=5)
        return

    try:
        results = await search_music(query, limit=6)
        me = await bot.get_me()
        bot_username = me.username or ""
        articles: list[InlineQueryResultArticle] = []
        for item in results:
            dur = format_duration(item.duration)
            deep_link = f"https://t.me/{bot_username}" if bot_username else item.url
            articles.append(
                InlineQueryResultArticle(
                    id=item.video_id,
                    title=item.title,
                    description=f"{item.uploader} • {dur}".strip(" •"),
                    input_message_content=InputTextMessageContent(
                        message_text=f"🎵 <b>{html.escape(item.title)}</b>\n🔗 {item.url}",
                        parse_mode="HTML",
                    ),
                    reply_markup=InlineKeyboardMarkup(
                        inline_keyboard=[
                            [
                                InlineKeyboardButton(
                                    text="⬇️ Botda MP3 yuklash",
                                    url=deep_link,
                                )
                            ]
                        ]
                    ),
                )
            )
        await inline_query.answer(articles, cache_time=60)
    except Exception:
        await inline_query.answer([], cache_time=5)
