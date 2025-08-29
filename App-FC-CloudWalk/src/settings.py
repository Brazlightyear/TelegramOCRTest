import os
from dotenv import load_dotenv

load_dotenv()

# Telegram
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ALERT_CHAT_ID = os.getenv("ALERT_CHAT_ID", "").strip()

# Keywords (comma-separated string)
_raw_kw = os.getenv("KEYWORDS", "")
KEYWORDS = [k.strip() for k in _raw_kw.split(",") if k.strip()]

# Postgres
PG_HOST = os.getenv("PG_HOST", "postgres")
PG_PORT = int(os.getenv("PG_PORT", "5432"))
PG_DB   = os.getenv("PG_DB", "frauddb")
PG_USER = os.getenv("PG_USER", "frauduser")
PG_PASSWORD = os.getenv("PG_PASSWORD", "fraudpass")
