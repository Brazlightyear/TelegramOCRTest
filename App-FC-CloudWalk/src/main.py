import logging
import re
import unicodedata
from typing import Iterable, List

from telegram import Update
from telegram.ext import ApplicationBuilder, ContextTypes, MessageHandler, filters

from .settings import BOT_TOKEN, KEYWORDS, PG_HOST, PG_PORT, PG_DB, PG_USER, PG_PASSWORD
from .db import DB
from .ocr import extract_text, find_brand_hits_from_fields


logging.basicConfig(
    format="%(asctime)s %(levelname)s %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# --- DB ---
db = DB(PG_HOST, PG_PORT, PG_DB, PG_USER, PG_PASSWORD)


# --- helpers ---
def _normalize(s: str) -> str:
    if not s:
        return ""
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return s.lower()

def find_hits_text(text: str, keywords: Iterable[str]) -> List[str]:
    """Match simples (case-insensitive, contém) para o TEXTO/caption."""
    text_low = (text or "").lower()
    out, seen = [], set()
    for kw in keywords or []:
        if kw and kw.lower() in text_low and kw not in seen:
            seen.add(kw); out.append(kw)
    return out

def find_hits_ocr(ocr_text: str, keywords: Iterable[str]) -> List[str]:
    """
    Match para OCR com normalização e *limite de palavra* (evita falsos positivos).
    Ex.: 'pix' não dá match em 'prefixo'.
    """
    base = _normalize(ocr_text or "")
    out, seen = [], set()
    for kw in keywords or []:
        k = _normalize(kw)
        if not k:
            continue
        if re.search(rf"\b{re.escape(k)}\b", base):
            if kw not in seen:
                seen.add(kw); out.append(kw)
    return out


# --- handlers ---
async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    if not message:
        return

    msg_text = message.text or ""
    hits_text = find_hits_text(msg_text, KEYWORDS)

    logger.info(f"Mensagem chat_id={message.chat_id} | hits_text={hits_text}")

    db.insert_message(
        msg_id=message.id,
        chat_id=message.chat_id,
        chat_title=message.chat.title if message.chat else "",
        user_id=message.from_user.id if message.from_user else None,
        username=message.from_user.username if message.from_user else None,
        date_iso=message.date.isoformat(),
        text=msg_text,
        has_image=False,
        image_text="",
        keywords_hit=hits_text,   # TEXTO
        ocr_hits=None,            # sem imagem
        alerted=False
    )


async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    if not message or not message.photo:
        return

    caption = message.caption or ""

    # baixa a foto (último = maior)
    file = await context.bot.get_file(message.photo[-1].file_id)
    img_path = f"/tmp/{message.chat_id}_{message.id}.jpg"
    await file.download_to_drive(img_path)

    # OCR (pt+eng)
    try:
        ocr_text = extract_text(img_path, lang="por+eng")
    except Exception as e:
        logger.error(f"OCR falhou: {e}")
        ocr_text = ""

    ocr_len = len(ocr_text or "")
    logger.info(f"OCR extraído ({ocr_len} chars)")

    # 1) Hits do TEXTO (caption)
    hits_text = find_hits_text(caption, KEYWORDS)

    # 2) Hits da IMAGEM (OCR):
    #    Primeiro, nosso matcher local com normalização + bordas de palavra,
    #    depois tentamos complementar com a função robusta do ocr.py (se compatível).
    hits_img_local = find_hits_ocr(ocr_text, KEYWORDS)

    try:
        hits_img_robust = find_brand_hits_from_fields(
            image_text=ocr_text or "",
            message_text="",                         # foca na imagem
            keywords_hit=",".join(hits_text) or "",
            brands=KEYWORDS,
            min_ratio=86,
        )
    except TypeError:
        hits_img_robust = []

    # união, preservando ordem baseada na lista local
    hits_img = hits_img_local[:]
    for h in hits_img_robust:
        if h not in hits_img:
            hits_img.append(h)

    # snippet de OCR p/ auditoria
    ocr_snippet = (ocr_text[:160] + "...") if ocr_text and len(ocr_text) > 160 else (ocr_text or "")

    logger.info(f"Imagem chat_id={message.chat_id} | hits_text={hits_text} | hits_img={hits_img}")

    db.insert_message(
        msg_id=message.id,
        chat_id=message.chat_id,
        chat_title=message.chat.title if message.chat else "",
        user_id=message.from_user.id if message.from_user else None,
        username=message.from_user.username if message.from_user else None,
        date_iso=message.date.isoformat(),
        text=caption,
        has_image=True,                 # mantido por compatibilidade
        image_text=ocr_snippet,         # "Trecho OCR"
        keywords_hit=hits_text,         # TEXTO
        ocr_hits=hits_img,              # ✅ IMAGEM -> "Marca (OCR)"
        alerted=False
    )


# --- app ---
def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN vazio. Configure no .env")
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(MessageHandler(filters.PHOTO & ~filters.COMMAND, handle_photo))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    logger.info("Bot iniciado.")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
