from __future__ import annotations

import asyncio
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yt_dlp

from bot.utils.ffmpeg import get_ffmpeg_path


class FileTooLargeError(Exception):
    pass


@dataclass
class MediaFile:
    path: Path
    kind: str  # "video" | "photo"
    width: int | None = None
    height: int | None = None
    duration: int | None = None


@dataclass
class DownloadedMedia:
    files: list[MediaFile]
    title: str
    uploader: str
    source_url: str


@dataclass
class DownloadedAudio:
    path: Path
    title: str
    performer: str
    duration: int | None
    thumbnail_path: Path | None
    source_url: str


@dataclass
class MusicResult:
    video_id: str
    title: str
    uploader: str
    duration: int | None
    url: str


@dataclass
class VideoPreviewInfo:
    title: str
    uploader: str
    duration: int | None
    url: str


VIDEO_EXTS = {".mp4", ".mkv", ".webm", ".mov", ".m4v"}
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}


def _base_opts(cookies_file: Path | None = None) -> dict[str, Any]:
    opts: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "nocheckcertificate": True,
        "geo_bypass": True,
        "ffmpeg_location": get_ffmpeg_path(),
        "http_headers": {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            )
        },
    }
    if cookies_file and cookies_file.exists():
        opts["cookiefile"] = str(cookies_file)
    return opts


def _extract_info_sync(url: str, cookies_file: Path | None = None) -> VideoPreviewInfo:
    opts = _base_opts(cookies_file)
    opts["skip_download"] = True
    opts["noplaylist"] = True
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
    return VideoPreviewInfo(
        title=(info.get("title") or "Video")[:120],
        uploader=(info.get("uploader") or info.get("channel") or "")[:80],
        duration=int(info["duration"]) if info.get("duration") else None,
        url=url,
    )


async def get_video_preview(url: str, cookies_file: Path | None = None) -> VideoPreviewInfo:
    return await asyncio.to_thread(_extract_info_sync, url, cookies_file)


def _download_video_sync(
    url: str,
    work_dir: Path,
    max_height: int | None,
    cookies_file: Path | None,
    max_bytes: int,
) -> DownloadedMedia:
    work_dir.mkdir(parents=True, exist_ok=True)
    opts = _base_opts(cookies_file)
    if max_height:
        fmt = (
            f"bestvideo[ext=mp4][height<={max_height}]+bestaudio[ext=m4a]/"
            f"best[ext=mp4][height<={max_height}]/"
            f"best[height<={max_height}]/best"
        )
    else:
        fmt = "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best"

    opts.update(
        {
            "format": fmt,
            "merge_output_format": "mp4",
            "outtmpl": str(work_dir / "%(autonumber)02d_%(id)s.%(ext)s"),
            "max_filesize": max_bytes,
            "playlistend": 10,  # Instagram carousels max 10 items
        }
    )

    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)

    title = (info.get("title") or "Media")[:120]
    uploader = (info.get("uploader") or info.get("channel") or "")[:80]

    entries = info.get("entries") if isinstance(info, dict) else None
    entry_meta: dict[str, dict[str, Any]] = {}
    if entries:
        for entry in entries:
            if entry and entry.get("id"):
                entry_meta[str(entry["id"])] = entry
    elif isinstance(info, dict) and info.get("id"):
        entry_meta[str(info["id"])] = info

    files: list[MediaFile] = []
    for path in sorted(work_dir.iterdir()):
        if not path.is_file():
            continue
        ext = path.suffix.lower()
        if ext in VIDEO_EXTS:
            if path.stat().st_size > max_bytes:
                raise FileTooLargeError()
            meta = next(
                (m for k, m in entry_meta.items() if k in path.stem),
                info if isinstance(info, dict) else {},
            )
            files.append(
                MediaFile(
                    path=path,
                    kind="video",
                    width=meta.get("width"),
                    height=meta.get("height"),
                    duration=int(meta["duration"]) if meta.get("duration") else None,
                )
            )
        elif ext in IMAGE_EXTS:
            files.append(MediaFile(path=path, kind="photo"))

    if not files:
        raise RuntimeError("No downloadable media found (file may exceed size limit or require login cookies).")

    return DownloadedMedia(
        files=files,
        title=title,
        uploader=uploader,
        source_url=url,
    )


async def download_video(
    url: str,
    work_dir: Path,
    max_height: int | None = 720,
    cookies_file: Path | None = None,
    max_bytes: int = 49 * 1024 * 1024,
) -> DownloadedMedia:
    return await asyncio.to_thread(
        _download_video_sync, url, work_dir, max_height, cookies_file, max_bytes
    )


def _download_audio_sync(
    url: str,
    work_dir: Path,
    cookies_file: Path | None,
    max_bytes: int,
) -> DownloadedAudio:
    work_dir.mkdir(parents=True, exist_ok=True)
    opts = _base_opts(cookies_file)
    opts.update(
        {
            "format": "bestaudio/best",
            "noplaylist": True,
            "writethumbnail": True,
            "outtmpl": str(work_dir / "%(id)s.%(ext)s"),
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                },
                {
                    "key": "FFmpegThumbnailsConvertor",
                    "format": "jpg",
                },
            ],
        }
    )

    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)

    mp3_files = sorted(work_dir.glob("*.mp3"))
    if not mp3_files:
        raise RuntimeError("Failed to extract MP3 audio.")
    mp3_path = mp3_files[0]
    if mp3_path.stat().st_size > max_bytes:
        raise FileTooLargeError()

    jpg_files = sorted(work_dir.glob("*.jpg"))
    thumb_path = jpg_files[0] if jpg_files else None

    raw_title = (info.get("track") or info.get("title") or "Audio").strip()
    performer = (info.get("artist") or info.get("uploader") or info.get("channel") or "").strip()

    # Split "Artist - Title" nicely if track metadata isn't separated
    if " - " in raw_title and not info.get("track"):
        parts = raw_title.split(" - ", 1)
        performer = parts[0].strip()
        raw_title = parts[1].strip()

    return DownloadedAudio(
        path=mp3_path,
        title=raw_title[:120],
        performer=performer[:100],
        duration=int(info["duration"]) if info.get("duration") else None,
        thumbnail_path=thumb_path,
        source_url=url,
    )


async def download_audio(
    url: str,
    work_dir: Path,
    cookies_file: Path | None = None,
    max_bytes: int = 49 * 1024 * 1024,
) -> DownloadedAudio:
    return await asyncio.to_thread(_download_audio_sync, url, work_dir, cookies_file, max_bytes)


def _search_music_sync(query: str, limit: int = 8) -> list[MusicResult]:
    opts = _base_opts(None)
    opts.update(
        {
            "extract_flat": True,
            "skip_download": True,
            "noplaylist": True,
        }
    )
    search_expr = f"ytsearch{limit}:{query}"
    with yt_dlp.YoutubeDL(opts) as ydl:
        data = ydl.extract_info(search_expr, download=False)

    results: list[MusicResult] = []
    for entry in data.get("entries") or []:
        if not entry:
            continue
        vid = entry.get("id")
        if not vid:
            continue
        # Skip livestreams or super long (>20 min) videos
        dur = entry.get("duration")
        if dur and dur > 1200:
            continue
        results.append(
            MusicResult(
                video_id=str(vid),
                title=(entry.get("title") or "Unknown")[:100],
                uploader=(entry.get("uploader") or entry.get("channel") or "")[:60],
                duration=int(dur) if dur else None,
                url=f"https://www.youtube.com/watch?v={vid}",
            )
        )
    return results


async def search_music(query: str, limit: int = 8) -> list[MusicResult]:
    return await asyncio.to_thread(_search_music_sync, query, limit)
