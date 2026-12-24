"""
AI'dan oldingi arzon filtr.
Maqsad: yuk e'loniga o'xshamagan xabarlarni OpenAI'ga YUBORMASLIK —
shu orqali xarajatni 70-90% kamaytirish.

Mantiq: xabar AI'ga yuboriladi FAQAT agar
  - telefon raqami bor, YOKI
  - kamida 2 ta logistika kalit so'zi bor.
"""
import re

# Telefon raqami: +998 90 123 45 67, 998901234567, 90-123-45-67 va h.k.
PHONE_RE = re.compile(r"(?:\+?998|8)?[\s\-]?\(?\d{2}\)?[\s\-]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2}")

# Logistika kalit so'zlari (lotin + kirill + ruscha)
KEYWORDS = [
    # og'irlik / hajm
    "tonna", "тонна", "kg", "кг", "kub", "куб", "m3", "м3", "litr",
    # transport
    "fura", "фура", "mashina", "машина", "tent", "тент", "izoterma", "изотерма",
    "refrijerator", "рефрижератор", "manipulyator", "манипулятор", "bortli",
    "konteyner", "контейнер", "gazel", "газель", "isuzu", "kamaz", "камаз",
    "avtovoz", "platforma", "площадка", "тягач",
    # yuk / harakat
    "yuk", "груз", "gruz", "kerak", "керак", "kere", "нужен", "нужна", "ищу",
    "olib", "yetkaz", "доставка", "перевозка", "перевозки", "yo'nalish",
    "yo`nalish", "yunalish", "направление", "загрузка", "выгрузка",
    # narx
    "narx", "нарх", "narxi", "summa", "сум", "so'm", "som", "цена", "kelishiladi",
    "договорная", "договор",
]

# Aniq yuk e'loni EMAS belgilари (qisqa xabarlar, faqat shular bo'lsa o'tkazib yuboriladi)
NEGATIVE_ONLY = {"salom", "rahmat", "ok", "👍", "assalomu alaykum", "+", "?"}

# Viloyat/davlat nomlari — AI'siz qo'pol yo'nalish signali (qayta post aniqlash uchun)
REGION_KEYWORDS = [
    "toshkent", "samarqand", "buxoro", "andijon", "farg'ona", "fargona",
    "namangan", "qashqadaryo", "surxondaryo", "xorazm", "navoiy",
    "jizzax", "sirdaryo", "qoraqalpog'iston", "nukus", "urganch", "qarshi",
    "termiz", "chirchiq", "angren", "marg'ilon", "kogon",
    "rossiya", "moskva", "qozog'iston", "qozogiston", "almaty", "astana",
    "turkiya", "istanbul", "xitoy", "tojikiston", "qirg'iziston", "qirgiziston",
]


def extract_phone_key(text: str) -> str:
    """
    Telefon raqamining oxirgi 9 raqamini ajratadi (AI'siz).
    Bir kishi bir yukni matnini o'zgartirib qayta post qilganda ham
    telefon raqami odatda o'zgarmaydi — shu orqali AI'dan oldin qayta
    postni aniqlash mumkin.
    """
    match = PHONE_RE.search(text)
    if not match:
        return ""
    digits = re.sub(r"\D", "", match.group())
    return digits[-9:] if len(digits) >= 9 else ""


def extract_region_key(text: str) -> str:
    """
    Matndagi viloyat/davlat nomlarini (AI'siz) qo'pol topib, kalit sifatida
    birlashtiradi. Telefon bilan birga ishlatilganda "bir xil telefon,
    boshqa yo'nalish" holatini bir xil deb noto'g'ri ushlab qolmaslik uchun.
    """
    lower = text.lower()
    found = sorted({kw for kw in REGION_KEYWORDS if kw in lower})
    return "|".join(found)


def looks_like_cargo(text: str) -> bool:
    """Xabar yuk e'loniga o'xshasa True qaytaradi (AI'ga yuborishga arziydi)."""
    if not text:
        return False

    stripped = text.strip()
    if len(stripped) < 15:
        return False

    lower = stripped.lower()

    # Faqat salomlashuv/emoji bo'lsa — rad et
    if lower in NEGATIVE_ONLY:
        return False

    # Telefon raqami bo'lsa — kuchli signal
    if PHONE_RE.search(stripped):
        return True

    # Kalit so'zlarni sanaymiz
    hits = sum(1 for kw in KEYWORDS if kw in lower)
    return hits >= 2
