"""
E'lon matnini takrorlikni aniqlash uchun normalizatsiya va hash.
Bir xil e'lon turli message_id yoki turli guruhda kelganda ham
bitta hash beradi -> takror saqlanmaydi.
"""
import re
import hashlib


def normalize_text(text: str) -> str:
    """Matnni solishtirishga tayyorlaydi: kichik harf, ortiqcha bo'shliqlarsiz."""
    if not text:
        return ""
    text = text.lower()
    # Telegram havola/username va emoji shovqinini biroz kamaytiramiz
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def content_hash(text: str) -> str:
    """Normalizatsiya qilingan matndan sha256 hash."""
    return hashlib.sha256(normalize_text(text).encode("utf-8")).hexdigest()


def phone_key(contact: str) -> str:
    """Telefon raqamidan oxirgi 9 raqamni ajratadi (formatdan qat'i nazar)."""
    if not contact:
        return ""
    digits = re.sub(r"\D", "", contact)
    return digits[-9:] if len(digits) >= 9 else ""


def listing_key(contact: str, origin: str, destination: str) -> str:
    """
    Semantik takror kaliti: telefon + yo'nalish.
    Bir odam bir xil yukni biroz o'zgartirib qayta tashlasa ham bitta kalit beradi.
    """
    phone = phone_key(contact)
    o = (origin or "").strip().lower()
    d = (destination or "").strip().lower()
    if not phone or not o:
        return ""  # ishonchli kalit yasab bo'lmadi
    raw = f"{phone}|{o}|{d}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
