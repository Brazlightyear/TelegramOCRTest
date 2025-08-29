import io
import os
import logging
from typing import Iterable, List, Optional

from PIL import Image, ImageOps, ImageFilter, ImageEnhance
import pytesseract

logger = logging.getLogger(__name__)

# -------------------------------
# Helpers
# -------------------------------

def _normalize(s: str) -> str:
    import unicodedata, re
    if not s:
        return ""
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.replace("\n", " ").strip()
    # collapse spaces
    return " ".join(s.split()).lower()

def _preprocess(img: Image.Image) -> Image.Image:
    """Prepara a imagem para OCR: escala, PB, remove ruído, aumenta contraste."""
    # converte para tons de cinza
    g = img.convert("L")
    # aumenta resolução (Telegram costuma reduzir)
    scale = 2 if min(g.size) < 1200 else 1.5
    if scale > 1:
        new_size = (int(g.width * scale), int(g.height * scale))
        g = g.resize(new_size, Image.BICUBIC)

    # equaliza e aumenta contraste nitidez
    g = ImageOps.autocontrast(g)
    g = g.filter(ImageFilter.MedianFilter(size=3))
    g = g.filter(ImageFilter.SHARPEN)

    # limiar simples (binarização)
    # mantém níveis médios para não destruir fontes finas
    return g.point(lambda x: 255 if x > 200 else (0 if x < 80 else x))

def _run_ocr(img: Image.Image, lang: str) -> str:
    """Tenta múltiplas configurações (PSM/OEM) e retorna o melhor texto."""
    attempts = [
        "--oem 1 --psm 6",      # bloco de texto
        "--oem 1 --psm 7",      # linha única
        "--oem 1 --psm 3",      # automático
        "--oem 1 --psm 11",     # texto esparso
    ]
    best = ""
    for cfg in attempts:
        try:
            text = pytesseract.image_to_string(img, lang=lang, config=cfg) or ""
            t = text.strip()
            if len(t) > len(best):
                best = t
        except Exception as e:
            logger.error(f"Tesseract falhou ({cfg}): {e}")
    return best

# -------------------------------
# API usada pelo main.py
# -------------------------------

def extract_text(path_or_bytes: str, lang: str = "por+eng") -> str:
    """
    Lê a imagem, faz pré-processamento e tenta OCR com várias configs.
    Salva uma cópia da imagem preprocessada em /tmp para auditoria.
    """
    try:
        if isinstance(path_or_bytes, (bytes, bytearray)):
            img = Image.open(io.BytesIO(path_or_bytes))
        else:
            img = Image.open(path_or_bytes)
    except Exception as e:
        logger.error(f"Falha ao abrir imagem: {e}")
        return ""

    img = img.convert("RGB")
    pre = _preprocess(img)

    # dump para auditoria
    try:
        dump_path = f"/tmp/ocr_pre_{os.path.basename(path_or_bytes) if isinstance(path_or_bytes, str) else 'mem'}.png"
        pre.save(dump_path)
        logger.info(f"Imagem preprocessada salva em {dump_path} ({pre.width}x{pre.height})")
    except Exception:
        pass

    text = _run_ocr(pre, lang=lang).strip()
    logger.info(f"OCR length={len(text)}")
    return text

# ---------------------------------
# Matching "inteligente" (opcional)
# ---------------------------------

def find_brand_hits_from_fields(
    image_text: Optional[str] = "",
    message_text: Optional[str] = "",
    keywords_hit: Optional[str] = "",
    brands: Optional[Iterable[str]] = None,
    min_ratio: int = 86,
) -> List[str]:
    """
    Versão robusta porém simples: busca marcas BRUTAS no texto da imagem;
    usa normalização e aceita pequenas variações (min_ratio ignorado aqui por simplicidade).
    """
    base = _normalize(image_text or "")
    out, seen = [], set()
    for b in (brands or []):
        nb = _normalize(b)
        if not nb:
            continue
        # limite de palavra aproximado
        if f" {nb} " in f" {base} ":
            if b not in seen:
                seen.add(b); out.append(b)
    return out
