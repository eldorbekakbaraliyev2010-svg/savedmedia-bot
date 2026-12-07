from __future__ import annotations

import asyncio

from aiogram import Bot, Router
from aiogram.filters import Command
from aiogram.types import Message

from bot.config import Config
from bot.db import Database

router = Router(name="admin")


def _is_admin(user_id: int | None, config: Config) -> bool:
    return bool(user_id and user_id in config.admin_ids)


@router.message(Command("admin"))
async def cmd_admin(message: Message, db: Database, config: Config) -> None:
    if not _is_admin(message.from_user.id if message.from_user else None, config):
        return

    stats = await db.get_stats()
    text = (
        "📊 <b>Bot Admin Panel</b>\n\n"
        f"👥 Users: <b>{stats.total_users}</b>\n"
        f"📥 Total downloads: <b>{stats.total_downloads}</b>\n"
        f"⚡ Cached files: <b>{stats.total_cached}</b>\n"
        f"⭐ Saved items: <b>{stats.total_saved}</b>\n\n"
        "Broadcast command:\n"
        "<code>/broadcast Your message here</code>"
    )
    await message.answer(text, parse_mode="HTML")


@router.message(Command("broadcast"))
async def cmd_broadcast(message: Message, bot: Bot, db: Database, config: Config) -> None:
    if not _is_admin(message.from_user.id if message.from_user else None, config):
        return

    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2 or not parts[1].strip():
        await message.answer("Usage: <code>/broadcast Your text</code>", parse_mode="HTML")
        return

    body = parts[1].strip()
    user_ids = await db.get_all_user_ids()
    status = await message.answer(f"📣 Broadcasting to {len(user_ids)} users...")

    sent = 0
    failed = 0
    for uid in user_ids:
        try:
            await bot.send_message(uid, body)
            sent += 1
        except Exception:
            failed += 1
        await asyncio.sleep(0.05)

    await status.edit_text(f"✅ Broadcast complete.\nSent: {sent}\nFailed: {failed}")
