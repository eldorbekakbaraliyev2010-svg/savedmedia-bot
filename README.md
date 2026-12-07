# Media & Music Saver Pro Bot (Telegram)

All-in-one Telegram bot for downloading **Instagram**, **YouTube**, and **TikTok** media, searching music, recognizing songs from videos/voice notes, and applying Pro audio effects.

## Features
- **Instagram, YouTube & TikTok Downloader** — Reels, Posts, Carousels, Shorts, Videos (with quality selector for YouTube), works in both DMs and Groups.
- **Instant Cache (`file_id`)** — Previously downloaded videos & tracks are sent back immediately without re-downloading.
- **Music Search** — Type any song name or artist in DM (or use Inline Mode `@yourbot song` in any chat) to get MP3 with metadata & cover art.
- **Music Search from Video / Voice** — Tap **🔍 Find Song** on any downloaded Reel/TikTok/YouTube video, or forward any video / video note / voice message directly to the bot (powered by `shazamio` + `FFmpeg`).
- **Audio Effects** — 1-tap `🌙 Slowed + Reverb`, `🔊 Bass Boost`, and `⚡ Speed Up`.
- **Saved Library (`/saved`)** — Bookmark and replay favorite videos & songs anytime.
- **Multi-language (`/lang`)** — Uzbek (`uz`), Russian (`ru`), English (`en`).
- **Admin Panel (`/admin`, `/broadcast`)** — Live stats and user broadcast.

## Setup

1. **Create a bot on Telegram**
   - Open `@BotFather` → `/newbot` → copy your `BOT_TOKEN`.
   - *(Optional for Inline Mode)* In `@BotFather`: `/setinline` → select your bot → set placeholder like `Search music...`.

2. **Configure environment**
   ```powershell
   Copy-Item .env.example .env
   ```
   Edit `.env` and paste your `BOT_TOKEN` (and optionally your Telegram user ID in `ADMIN_IDS`).

3. **Install dependencies**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

4. **Run the bot**
   ```powershell
   python -m bot.main
   ```

## Optional: Instagram Stories / Login-walled Posts
Export Netscape-format `cookies.txt` from a logged-in browser session, place it in `./data/cookies.txt` (for Docker) or the project root (local), and set `COOKIES_FILE` in `.env`.

## 24/7 Deployment

### Option A: VPS (Ubuntu + Docker Compose)
1. Copy the project to your server (or `git clone` your repo).
2. Create `.env` with your `BOT_TOKEN` (and `ADMIN_IDS`).
3. Start in the background (auto-restarts on reboot or crash):
   ```bash
   docker compose up -d --build
   ```
4. View live logs:
   ```bash
   docker compose logs -f
   ```

### Option B: Railway / Render / Fly.io
1. Push this repo to GitHub (make sure `.env` is NOT committed — it is already in `.gitignore`).
2. Create a new service from the GitHub repo — it automatically detects `Dockerfile`.
3. Add environment variable `BOT_TOKEN` (and optional `ADMIN_IDS`) in the platform dashboard and deploy.
