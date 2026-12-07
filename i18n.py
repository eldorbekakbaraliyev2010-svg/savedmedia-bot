from __future__ import annotations

TEXTS: dict[str, dict[str, str]] = {
    "uz": {
        "welcome": (
            "👋 <b>Salom! Men Media & Music Saver Pro botman.</b>\n\n"
            "Nimalar qila olaman:\n"
            "📥 <b>Instagram, YouTube, TikTok</b> — link yuboring, video/rasm yuklab beraman\n"
            "🎵 <b>Musiqa qidirish</b> — qo‘shiq nomi yoki xonandani yozing\n"
            "🎬 <b>Videodan musiqa topish</b> — video, Reels, TikTok yoki ovozli xabar yuboring\n"
            "✨ <b>Audio effektlar</b> — Slowed + Reverb, Bass Boost, Speed Up\n"
            "⭐ <b>Saqlanganlar</b> — /saved orqali sevimlilarni oching\n"
            "🌐 <b>Til</b> — /lang"
        ),
        "downloading": "⏳ Yuklanmoqda...",
        "searching": "🔎 Musiqa qidirilmoqda...",
        "recognizing": "🎧 Videodagi/ovozdagi qo‘shiq aniqlanmoqda...",
        "applying_effect": "✨ Effekt qo‘llanmoqda...",
        "choose_yt_quality": "🎬 <b>{title}</b>\n\nFormat yoki sifatni tanlang:",
        "search_results": "🎵 <b>«{query}»</b> bo‘yicha topilgan qo‘shiqlar:\nKeraklisini tanlang:",
        "no_results": "😕 Hech narsa topilmadi. Boshqacha nom bilan urinib ko‘ring.",
        "song_found": "🎶 <b>Topildi!</b>\n\n<b>{title}</b>\n👤 {artist}",
        "song_not_found": "😕 Bu video/ovozdan qo‘shiqni aniqlab bo‘lmadi. Boshqa parcha bilan urinib ko‘ring.",
        "too_large": "⚠️ Fayl hajmi Telegram limitidan ({max_mb} MB) katta. Pastroq sifat yoki MP3 ni tanlang.",
        "error": "❌ Xatolik yuz berdi: {error}",
        "saved_ok": "⭐ Saqlanganlarga qo‘shildi! (/saved)",
        "saved_empty": "📂 Saqlanganlar ro‘yxatingiz bo‘sh.\nVideo yoki qo‘shiq ostidagi <b>⭐ Saqlash</b> tugmasini bosing.",
        "saved_header": "⭐ <b>Saqlanganlaringiz:</b>",
        "deleted_ok": "🗑 O‘chirildi.",
        "btn_mp3": "🎵 MP3 ajratish",
        "btn_find_song": "🔍 Qo‘shiqni topish",
        "btn_save": "⭐ Saqlash",
        "btn_download_full": "⬇️ To‘liq MP3 yuklash",
        "btn_slowed": "🌙 Slowed+Reverb",
        "btn_bass": "🔊 Bass Boost",
        "btn_speedup": "⚡ Speed Up",
        "lang_choose": "🌐 Tilni tanlang / Выберите язык / Choose language:",
        "lang_saved": "✅ Til o‘zbekchaga o‘zgartirildi.",
    },
    "ru": {
        "welcome": (
            "👋 <b>Привет! Я Media & Music Saver Pro бот.</b>\n\n"
            "Что я умею:\n"
            "📥 <b>Instagram, YouTube, TikTok</b> — отправьте ссылку для скачивания\n"
            "🎵 <b>Поиск музыки</b> — напишите название песни или исполнителя\n"
            "🎬 <b>Поиск музыки из видео</b> — отправьте видео, кружок или голосовое\n"
            "✨ <b>Аудио эффекты</b> — Slowed + Reverb, Bass Boost, Speed Up\n"
            "⭐ <b>Сохранённые</b> — /saved\n"
            "🌐 <b>Язык</b> — /lang"
        ),
        "downloading": "⏳ Скачиваю...",
        "searching": "🔎 Ищу музыку...",
        "recognizing": "🎧 Распознаю трек из видео/аудио...",
        "applying_effect": "✨ Применяю эффект...",
        "choose_yt_quality": "🎬 <b>{title}</b>\n\nВыберите качество или формат:",
        "search_results": "🎵 Результаты по запросу <b>«{query}»</b>:\nВыберите трек:",
        "no_results": "😕 Ничего не найдено. Попробуйте другой запрос.",
        "song_found": "🎶 <b>Найдено!</b>\n\n<b>{title}</b>\n👤 {artist}",
        "song_not_found": "😕 Не удалось распознать песню. Попробуйте другой фрагмент.",
        "too_large": "⚠️ Файл превышает лимит Telegram ({max_mb} МБ). Выберите качество ниже или MP3.",
        "error": "❌ Ошибка: {error}",
        "saved_ok": "⭐ Сохранено! (/saved)",
        "saved_empty": "📂 Ваш список сохранённых пуст.\nНажмите <b>⭐ Сохранить</b> под любым видео или треком.",
        "saved_header": "⭐ <b>Ваши сохранённые:</b>",
        "deleted_ok": "🗑 Удалено.",
        "btn_mp3": "🎵 Извлечь MP3",
        "btn_find_song": "🔍 Найти песню",
        "btn_save": "⭐ Сохранить",
        "btn_download_full": "⬇️ Скачать полный MP3",
        "btn_slowed": "🌙 Slowed+Reverb",
        "btn_bass": "🔊 Bass Boost",
        "btn_speedup": "⚡ Speed Up",
        "lang_choose": "🌐 Tilni tanlang / Выберите язык / Choose language:",
        "lang_saved": "✅ Язык изменён на русский.",
    },
    "en": {
        "welcome": (
            "👋 <b>Hi! I'm Media & Music Saver Pro Bot.</b>\n\n"
            "What I can do:\n"
            "📥 <b>Instagram, YouTube, TikTok</b> — send a link to download\n"
            "🎵 <b>Music Search</b> — type a song title or artist\n"
            "🎬 <b>Music Search from Video</b> — send any video, video note, or voice message\n"
            "✨ <b>Audio Effects</b> — Slowed + Reverb, Bass Boost, Speed Up\n"
            "⭐ <b>Saved Library</b> — /saved\n"
            "🌐 <b>Language</b> — /lang"
        ),
        "downloading": "⏳ Downloading...",
        "searching": "🔎 Searching music...",
        "recognizing": "🎧 Identifying song from video/audio...",
        "applying_effect": "✨ Applying audio effect...",
        "choose_yt_quality": "🎬 <b>{title}</b>\n\nChoose quality or format:",
        "search_results": "🎵 Results for <b>«{query}»</b>:\nTap a track to download:",
        "no_results": "😕 No results found. Try a different query.",
        "song_found": "🎶 <b>Song Found!</b>\n\n<b>{title}</b>\n👤 {artist}",
        "song_not_found": "😕 Couldn't recognize a song from this clip. Try another segment.",
        "too_large": "⚠️ File exceeds Telegram's {max_mb} MB bot limit. Try a lower quality or MP3.",
        "error": "❌ Error: {error}",
        "saved_ok": "⭐ Saved to your library! (/saved)",
        "saved_empty": "📂 Your saved library is empty.\nTap <b>⭐ Save</b> under any video or track.",
        "saved_header": "⭐ <b>Your Saved Library:</b>",
        "deleted_ok": "🗑 Deleted.",
        "btn_mp3": "🎵 Extract MP3",
        "btn_find_song": "🔍 Find Song",
        "btn_save": "⭐ Save",
        "btn_download_full": "⬇️ Download Full MP3",
        "btn_slowed": "🌙 Slowed+Reverb",
        "btn_bass": "🔊 Bass Boost",
        "btn_speedup": "⚡ Speed Up",
        "lang_choose": "🌐 Tilni tanlang / Выберите язык / Choose language:",
        "lang_saved": "✅ Language set to English.",
    },
}


def t(lang: str, key: str, **kwargs: object) -> str:
    bucket = TEXTS.get(lang, TEXTS["uz"])
    template = bucket.get(key, TEXTS["en"].get(key, key))
    return template.format(**kwargs) if kwargs else template
