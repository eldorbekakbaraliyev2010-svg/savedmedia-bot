from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Config:
    bot_token: str
    admin_ids: tuple[int, ...]
    cookies_file: Path | None
    max_file_size_mb: int
    temp_dir: Path
    db_path: Path

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024


def load_config() -> Config:
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token or token == "your_telegram_bot_token_here":
        raise RuntimeError(
            "BOT_TOKEN is missing. Copy .env.example to .env and set your Telegram bot token from @BotFather."
        )

    admin_raw = os.getenv("ADMIN_IDS", "").strip()
    admin_ids = tuple(
        int(item.strip())
        for item in admin_raw.split(",")
        if item.strip().isdigit()
    )

    cookies_raw = os.getenv("COOKIES_FILE", "").strip()
    cookies_path = Path(cookies_raw) if cookies_raw else None
    if cookies_path and not cookies_path.exists():
        cookies_path = None

    max_mb = int(os.getenv("MAX_FILE_SIZE_MB", "49"))
    temp_dir = Path(os.getenv("TEMP_DIR", "tmp_downloads"))
    temp_dir.mkdir(parents=True, exist_ok=True)

    db_path = Path(os.getenv("DB_PATH", "bot_data.sqlite3"))

    return Config(
        bot_token=token,
        admin_ids=admin_ids,
        cookies_file=cookies_path,
        max_file_size_mb=max_mb,
        temp_dir=temp_dir,
        db_path=db_path,
    )
