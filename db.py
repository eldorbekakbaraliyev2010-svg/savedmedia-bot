from __future__ import annotations

import hashlib
import json
import secrets
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import aiosqlite


@dataclass
class SavedItem:
    id: int
    user_id: int
    media_type: str  # "video" | "audio" | "photo"
    file_id: str
    title: str
    performer: str
    source_url: str
    created_at: str


@dataclass
class CachedMedia:
    cache_key: str
    media_type: str
    file_id: str
    title: str
    performer: str


@dataclass
class BotStats:
    total_users: int
    total_downloads: int
    total_saved: int
    total_cached: int


class Database:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    async def init(self) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT DEFAULT '',
                    full_name TEXT DEFAULT '',
                    lang TEXT DEFAULT 'uz',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS saved_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    media_type TEXT NOT NULL,
                    file_id TEXT NOT NULL,
                    title TEXT NOT NULL DEFAULT '',
                    performer TEXT NOT NULL DEFAULT '',
                    source_url TEXT NOT NULL DEFAULT '',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS media_cache (
                    cache_key TEXT PRIMARY KEY,
                    media_type TEXT NOT NULL,
                    file_id TEXT NOT NULL,
                    title TEXT NOT NULL DEFAULT '',
                    performer TEXT NOT NULL DEFAULT '',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS callback_store (
                    token TEXT PRIMARY KEY,
                    payload TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS downloads_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    platform TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            await db.execute(
                "CREATE INDEX IF NOT EXISTS idx_saved_user ON saved_items(user_id, id DESC)"
            )
            await db.commit()

    # --- Users & Language ---

    async def upsert_user(self, user_id: int, username: str = "", full_name: str = "") -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT INTO users (user_id, username, full_name)
                VALUES (?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    username = excluded.username,
                    full_name = excluded.full_name
                """,
                (user_id, username or "", full_name or ""),
            )
            await db.commit()

    async def get_user_lang(self, user_id: int) -> str:
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                "SELECT lang FROM users WHERE user_id = ?", (user_id,)
            ) as cursor:
                row = await cursor.fetchone()
                return row[0] if row and row[0] else "uz"

    async def set_user_lang(self, user_id: int, lang: str) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT INTO users (user_id, lang) VALUES (?, ?)
                ON CONFLICT(user_id) DO UPDATE SET lang = excluded.lang
                """,
                (user_id, lang),
            )
            await db.commit()

    async def get_all_user_ids(self) -> list[int]:
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute("SELECT user_id FROM users") as cursor:
                rows = await cursor.fetchall()
                return [int(r[0]) for r in rows]

    # --- Instant Media Cache ---

    @staticmethod
    def make_cache_key(kind: str, identifier: str) -> str:
        raw = f"{kind}:{identifier.strip()}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]

    async def get_cache(self, cache_key: str) -> CachedMedia | None:
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                "SELECT cache_key, media_type, file_id, title, performer FROM media_cache WHERE cache_key = ?",
                (cache_key,),
            ) as cursor:
                row = await cursor.fetchone()
                return CachedMedia(*row) if row else None

    async def set_cache(
        self,
        cache_key: str,
        media_type: str,
        file_id: str,
        title: str = "",
        performer: str = "",
    ) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT OR REPLACE INTO media_cache (cache_key, media_type, file_id, title, performer)
                VALUES (?, ?, ?, ?, ?)
                """,
                (cache_key, media_type, file_id, title[:200], performer[:120]),
            )
            await db.commit()

    # --- Callback Payload Store ---

    async def put_payload(self, payload: dict[str, Any]) -> str:
        token = secrets.token_urlsafe(8)[:12]
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT OR REPLACE INTO callback_store (token, payload) VALUES (?, ?)",
                (token, json.dumps(payload, ensure_ascii=False)),
            )
            await db.commit()
        return token

    async def get_payload(self, token: str) -> dict[str, Any] | None:
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                "SELECT payload FROM callback_store WHERE token = ?", (token,)
            ) as cursor:
                row = await cursor.fetchone()
                if not row:
                    return None
                return json.loads(row[0])

    # --- Saved Items ---

    async def save_item(
        self,
        user_id: int,
        media_type: str,
        file_id: str,
        title: str = "",
        performer: str = "",
        source_url: str = "",
    ) -> int:
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                """
                INSERT INTO saved_items (user_id, media_type, file_id, title, performer, source_url)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (user_id, media_type, file_id, title[:200], performer[:120], source_url[:500]),
            )
            await db.commit()
            return int(cursor.lastrowid)

    async def list_saved(self, user_id: int, limit: int = 15, offset: int = 0) -> list[SavedItem]:
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                """
                SELECT id, user_id, media_type, file_id, title, performer, source_url, created_at
                FROM saved_items
                WHERE user_id = ?
                ORDER BY id DESC
                LIMIT ? OFFSET ?
                """,
                (user_id, limit, offset),
            ) as cursor:
                rows = await cursor.fetchall()
                return [SavedItem(*row) for row in rows]

    async def get_saved_item(self, user_id: int, item_id: int) -> SavedItem | None:
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                """
                SELECT id, user_id, media_type, file_id, title, performer, source_url, created_at
                FROM saved_items
                WHERE user_id = ? AND id = ?
                """,
                (user_id, item_id),
            ) as cursor:
                row = await cursor.fetchone()
                return SavedItem(*row) if row else None

    async def delete_saved_item(self, user_id: int, item_id: int) -> bool:
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "DELETE FROM saved_items WHERE user_id = ? AND id = ?",
                (user_id, item_id),
            )
            await db.commit()
            return cursor.rowcount > 0

    # --- Analytics ---

    async def log_download(self, user_id: int, platform: str, kind: str) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT INTO downloads_log (user_id, platform, kind) VALUES (?, ?, ?)",
                (user_id, platform, kind),
            )
            await db.commit()

    async def get_stats(self) -> BotStats:
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute("SELECT COUNT(*) FROM users") as c1:
                users = (await c1.fetchone())[0]
            async with db.execute("SELECT COUNT(*) FROM downloads_log") as c2:
                downloads = (await c2.fetchone())[0]
            async with db.execute("SELECT COUNT(*) FROM saved_items") as c3:
                saved = (await c3.fetchone())[0]
            async with db.execute("SELECT COUNT(*) FROM media_cache") as c4:
                cached = (await c4.fetchone())[0]
        return BotStats(
            total_users=users,
            total_downloads=downloads,
            total_saved=saved,
            total_cached=cached,
        )
