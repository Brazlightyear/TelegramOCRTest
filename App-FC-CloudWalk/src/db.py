import psycopg2
from typing import Any
from .settings import PG_HOST, PG_PORT, PG_DB, PG_USER, PG_PASSWORD

def _to_csv(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (list, tuple, set)):
        return ",".join(str(x) for x in value if x is not None)
    return str(value)

class DB:
    def __init__(self, host, port, db, user, password):
        self.conn = psycopg2.connect(
            host=host, port=port, dbname=db, user=user, password=password
        )
        self.conn.autocommit = True
        self._ensure_schema()

    def _ensure_schema(self):
        with self.conn.cursor() as cur:
            cur.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id BIGSERIAL PRIMARY KEY,
                msg_id BIGINT,
                chat_id BIGINT,
                chat_title TEXT,
                user_id BIGINT,
                username TEXT,
                date TIMESTAMPTZ,
                text TEXT,
                has_image BOOLEAN,
                image_text TEXT,
                keywords_hit TEXT,
                ocr_hits TEXT,
                alerted BOOLEAN
            );
            CREATE INDEX IF NOT EXISTS idx_messages_date ON messages(date);
            CREATE INDEX IF NOT EXISTS idx_messages_alerted ON messages(alerted);
            CREATE INDEX IF NOT EXISTS idx_messages_chat ON messages(chat_title);
            """)
            cur.execute("""ALTER TABLE messages ADD COLUMN IF NOT EXISTS ocr_hits TEXT;""")

    def insert_message(self, msg_id, chat_id, chat_title, user_id, username,
                       date_iso, text, has_image, image_text, keywords_hit, ocr_hits=None, alerted=False):
        """Insere mensagem.
        - keywords_hit: lista/str das palavras encontradas no TEXTO.
        - ocr_hits: lista/str das palavras encontradas na IMAGEM (OCR). Opcional p/ retrocompatibilidade.
        """
        with self.conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO messages
                    (msg_id, chat_id, chat_title, user_id, username, date, text, has_image, image_text, keywords_hit, ocr_hits, alerted)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """,
                (
                    int(msg_id) if msg_id is not None else None,
                    int(chat_id) if chat_id is not None else None,
                    chat_title,
                    int(user_id) if user_id is not None else None,
                    username,
                    date_iso,
                    text,
                    bool(has_image),
                    image_text,
                    _to_csv(keywords_hit),
                    _to_csv(ocr_hits),
                    bool(alerted),
                )
            )
