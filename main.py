from __future__ import annotations

import asyncio
import logging
import os

from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.types import BotCommand

from bot.config import load_config
from bot.db import Database
from bot.handlers import admin, links, music, recognize, start


async def _start_health_server(port: int) -> web.AppRunner:
    async def handle_health(_request: web.Request) -> web.Response:
        return web.Response(text="OK")

    app = web.Application()
    app.router.add_get("/", handle_health)
    app.router.add_get("/health", handle_health)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    logging.info("Healthcheck server listening on port %s", port)
    return runner


async def run_bot() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    config = load_config()
    db = Database(config.db_path)
    await db.init()

    bot = Bot(token=config.bot_token)
    dp = Dispatcher()

    # Dependency injection for all handlers
    dp["config"] = config
    dp["db"] = db

    # Router priority order matters!
    dp.include_router(start.router)
    dp.include_router(admin.router)
    dp.include_router(links.router)
    dp.include_router(recognize.router)
    dp.include_router(music.router)

    await bot.set_my_commands(
        [
            BotCommand(command="start", description="Botni boshlash / Start"),
            BotCommand(command="saved", description="Saqlangan video va qo'shiqlar"),
            BotCommand(command="lang", description="Tilni o'zgartirish (UZ/RU/EN)"),
            BotCommand(command="help", description="Yordam / Help"),
        ]
    )

    health_runner: web.AppRunner | None = None
    port_raw = os.getenv("PORT", "").strip()
    if port_raw.isdigit():
        health_runner = await _start_health_server(int(port_raw))

    logging.info("Media & Music Saver Pro Bot started!")
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        if health_runner:
            await health_runner.cleanup()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(run_bot())
