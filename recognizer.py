from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from shazamio import Shazam

from bot.utils.ffmpeg import extract_audio_sample


@dataclass(frozen=True)
class RecognizedTrack:
    title: str
    artist: str
    cover_url: str | None
    shazam_url: str | None

    @property
    def search_query(self) -> str:
        return f"{self.artist} - {self.title}".strip(" -")


async def _shazam_recognize_path(shazam: Shazam, sample_path: Path) -> dict[str, Any]:
    if hasattr(shazam, "recognize"):
        return await shazam.recognize(str(sample_path))
    return await shazam.recognize_song(str(sample_path))


def _parse_shazam_response(data: dict[str, Any]) -> RecognizedTrack | None:
    track = data.get("track")
    if not isinstance(track, dict):
        return None
    title = (track.get("title") or "").strip()
    artist = (track.get("subtitle") or "").strip()
    if not title:
        return None
    images = track.get("images") or {}
    cover_url = images.get("coverarthq") or images.get("coverart")
    shazam_url = track.get("url")
    return RecognizedTrack(
        title=title,
        artist=artist,
        cover_url=cover_url,
        shazam_url=shazam_url,
    )


async def recognize_from_media(media_path: Path, work_dir: Path) -> RecognizedTrack | None:
    """Extract clean audio sample(s) from video/audio and identify track via Shazam."""
    work_dir.mkdir(parents=True, exist_ok=True)
    shazam = Shazam()

    # Try beginning first (0..18s), then middle (15..33s) if the intro was silent/speech
    for idx, start_sec in enumerate((0, 15)):
        sample_path = work_dir / f"sample_{idx}.mp3"
        try:
            await extract_audio_sample(
                media_path, sample_path, start_sec=start_sec, duration_sec=18
            )
            if not sample_path.exists() or sample_path.stat().st_size < 4096:
                continue
            result = await _shazam_recognize_path(shazam, sample_path)
            parsed = _parse_shazam_response(result)
            if parsed:
                return parsed
        except Exception:
            continue

    return None
