from __future__ import annotations

import asyncio
import shutil
from functools import lru_cache
from pathlib import Path
from typing import Literal

AudioEffect = Literal["slowed", "bass", "speedup"]


@lru_cache(maxsize=1)
def get_ffmpeg_path() -> str:
    """Return path to system ffmpeg or fall back to imageio-ffmpeg's bundled binary."""
    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        return system_ffmpeg

    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as exc:
        raise RuntimeError(
            "FFmpeg is not installed. Install ffmpeg or `pip install imageio-ffmpeg`."
        ) from exc


async def run_ffmpeg(*args: str) -> None:
    ffmpeg = get_ffmpeg_path()
    proc = await asyncio.create_subprocess_exec(
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    _, stderr = await proc.communicate()
    if proc.returncode != 0:
        err_msg = stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"FFmpeg failed: {err_msg or 'unknown error'}")


async def extract_audio_sample(
    input_path: Path,
    output_path: Path,
    start_sec: int = 0,
    duration_sec: int = 18,
) -> Path:
    """Extract a short mono MP3 clip from any video/audio file for song recognition."""
    args: list[str] = []
    if start_sec > 0:
        args.extend(["-ss", str(start_sec)])
    args.extend(
        [
            "-i",
            str(input_path),
            "-t",
            str(duration_sec),
            "-vn",
            "-ac",
            "1",
            "-ar",
            "44100",
            "-b:a",
            "128k",
            str(output_path),
        ]
    )
    await run_ffmpeg(*args)
    return output_path


async def extract_full_mp3(input_path: Path, output_path: Path) -> Path:
    """Extract full MP3 audio from a video file."""
    await run_ffmpeg(
        "-i",
        str(input_path),
        "-vn",
        "-acodec",
        "libmp3lame",
        "-q:a",
        "2",
        str(output_path),
    )
    return output_path


async def apply_audio_effect(
    input_path: Path,
    output_path: Path,
    effect: AudioEffect,
) -> Path:
    """Apply popular audio effects (Slowed+Reverb, Bass Boost, Speed Up) via FFmpeg."""
    if effect == "slowed":
        # Lower pitch & tempo (~0.85x) + spacious echo/reverb
        af = "asetrate=44100*0.85,aresample=44100,aecho=0.8:0.88:60:0.4"
    elif effect == "bass":
        # Punchy low-end boost with soft limiter to avoid clipping
        af = "bass=g=10:f=110:w=0.6,alimiter=limit=0.95"
    elif effect == "speedup":
        # Nightcore / Speed Up (~1.22x)
        af = "asetrate=44100*1.22,aresample=44100"
    else:
        raise ValueError(f"Unknown audio effect: {effect}")

    await run_ffmpeg(
        "-i",
        str(input_path),
        "-vn",
        "-af",
        af,
        "-acodec",
        "libmp3lame",
        "-b:a",
        "192k",
        str(output_path),
    )
    return output_path
