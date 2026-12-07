from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

Platform = Literal["instagram", "youtube", "tiktok"]

URL_REGEX = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)

PLATFORM_PATTERNS: list[tuple[Platform, re.Pattern[str]]] = [
    (
        "instagram",
        re.compile(
            r"https?://(?:www\.|m\.)?(?:instagram\.com|instagr\.am|ddinstagram\.com)/[^\s]+",
            re.IGNORECASE,
        ),
    ),
    (
        "youtube",
        re.compile(
            r"https?://(?:www\.|m\.|music\.)?(?:youtube\.com|youtu\.be)/[^\s]+",
            re.IGNORECASE,
        ),
    ),
    (
        "tiktok",
        re.compile(
            r"https?://(?:www\.|m\.|vm\.|vt\.)?tiktok\.com/[^\s]+",
            re.IGNORECASE,
        ),
    ),
]


@dataclass(frozen=True)
class DetectedLink:
    platform: Platform
    url: str


def detect_supported_link(text: str | None) -> DetectedLink | None:
    if not text:
        return None
    for match in URL_REGEX.finditer(text):
        raw_url = match.group(0).rstrip(".,!?;:)")
        for platform, pattern in PLATFORM_PATTERNS:
            if pattern.match(raw_url):
                return DetectedLink(platform=platform, url=raw_url)
    return None


def format_duration(seconds: int | float | None) -> str:
    if not seconds:
        return "0:00"
    total = int(seconds)
    mins, secs = divmod(total, 60)
    hours, mins = divmod(mins, 60)
    if hours:
        return f"{hours}:{mins:02d}:{secs:02d}"
    return f"{mins}:{secs:02d}"
