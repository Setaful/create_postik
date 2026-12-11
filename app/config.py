import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

@dataclass(frozen=True)
class Settings:
    bot_token: str = os.getenv("BOT_TOKEN", "").strip()
    admin_user_id: int = int(os.getenv("ADMIN_USER_ID", "0") or "0")
    channel_id: str = os.getenv("CHANNEL_ID", "").strip()
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "").strip()
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-3.8-flash").strip()
    footer_text: str = os.getenv(
        "FOOTER_TEXT",
        "⭐️ Чат: https://t.me/nte_tomato_news_chat\\n⭐️ TikTok: https://www.tiktok.com/@tomato_news_nte_rus"
    ).replace("\\n", "\n")
    max_source_chars: int = int(os.getenv("MAX_SOURCE_CHARS", "14000"))
    max_video_bytes: int = int(os.getenv("MAX_VIDEO_BYTES", "18000000"))
    database_path: str = os.getenv("DATABASE_PATH", "data/editor.sqlite3")

settings = Settings()

def validate_settings():
    missing = []
    if not settings.bot_token:
        missing.append("BOT_TOKEN")
    if not settings.admin_user_id:
        missing.append("ADMIN_USER_ID")
    if not settings.gemini_api_key:
        missing.append("GEMINI_API_KEY")
    if missing:
        raise RuntimeError("Заполни обязательные переменные в .env: " + ", ".join(missing))
    Path(settings.database_path).parent.mkdir(parents=True, exist_ok=True)
