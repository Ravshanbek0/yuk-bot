"""
Telethon Userbot Scraper
Telegram guruhlaridan yuk e'lonlarini real vaqtda yig'adi.
"""
import asyncio
import logging
import os
import httpx
from datetime import datetime, timezone, timedelta
from dotenv import load_dotenv
from telethon import TelegramClient, events
from telethon.errors import FloodWaitError, ChannelPrivateError
from ai_parser import parse_cargo_message
from prefilter import looks_like_cargo, extract_phone_key, extract_region_key
from dedup import content_hash, RecentHashCache, PhoneWindowCache

# AI'dan oldin takror e'lonlarni ushlash uchun xotira keshi (so'zma-so'z bir xil matn)
recent_hashes = RecentHashCache(maxsize=5000)

# AI'dan oldin telefon+yo'nalish bo'yicha qayta postlarni ushlash
# (matn biroz o'zgartirilgan bo'lsa ham) — OpenAI xarajatini tejaydi
REPOST_DEDUP_WINDOW_HOURS = float(os.environ.get("REPOST_DEDUP_WINDOW_HOURS", "3"))
recent_phone_windows = PhoneWindowCache(window_seconds=int(REPOST_DEDUP_WINDOW_HOURS * 3600))


def is_repost(text: str) -> bool:
    """
    Telefon + qo'pol yo'nalish oynasi bo'yicha yaqinda ko'rilgan qayta post bo'lsa True.
    Telefon topilmasa (ishonchli kalit yo'q) — hech qachon repost demaymiz.
    """
    phone = extract_phone_key(text)
    if not phone:
        return False
    key = f"{phone}:{extract_region_key(text)}"
    return recent_phone_windows.seen(key)


class ScrapeStats:
    """
    Real xabar oqimida har bosqichda nechta xabar to'xtatilayotganini sanaydi.
    Bir necha kun ishlagandan keyin log'dagi STATS qatorlari — taxmin emas,
    haqiqiy AI'ga yuborilish foizini beradi (xarajat hisobi shunga asoslanadi).
    """
    def __init__(self):
        self.total = 0
        self.prefilter_rejected = 0
        self.exact_dup_rejected = 0
        self.repost_rejected = 0
        self.ai_sent = 0

    def snapshot_and_reset(self) -> dict:
        data = vars(self).copy()
        self.total = 0
        self.prefilter_rejected = 0
        self.exact_dup_rejected = 0
        self.repost_rejected = 0
        self.ai_sent = 0
        return data


stats = ScrapeStats()


async def stats_reporter(interval_seconds: int = 3600):
    """Har soatda (standart) STATS qatorini log qiladi va hisoblagichlarni tozalaydi."""
    while True:
        await asyncio.sleep(interval_seconds)
        s = stats.snapshot_and_reset()
        total = s["total"] or 1
        logger.info(
            "STATS (oxirgi %ds): jami=%d | prefiltr_rad=%d (%.1f%%) | aynan_takror=%d (%.1f%%) | "
            "qayta_post=%d (%.1f%%) | AI_ga_yuborildi=%d (%.1f%%)",
            interval_seconds, s["total"],
            s["prefilter_rejected"], s["prefilter_rejected"] / total * 100,
            s["exact_dup_rejected"], s["exact_dup_rejected"] / total * 100,
            s["repost_rejected"], s["repost_rejected"] / total * 100,
            s["ai_sent"], s["ai_sent"] / total * 100,
        )

# E'longa reply qilib yozilganda — yuk yopilgani/ketgani bildiruvchi so'zlar
CLOSE_WORDS = [
    "yopildi", "yopdim", "yopik", "tushdi", "tushdi yuk", "ketdi", "ket di",
    "band", "bandida", "topildi", "topdik", "berildi", "berdik", "bo'ldi", "boldi",
    "закрыт", "занят", "уехал", "уехала", "ушло", "ушёл", "нашли", "взяли", "есть",
]

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

API_ID = int(os.environ["TELETHON_API_ID"])
API_HASH = os.environ["TELETHON_API_HASH"]
SESSION_NAME = os.environ.get("TELETHON_SESSION_NAME", "scraper_session")
BACKEND_URL = os.environ.get("BACKEND_URL", "http://backend:8000")
# Boshlang'ich yig'ishda faqat oxirgi shuncha soatlik xabarlar olinadi
INITIAL_SCRAPE_HOURS = int(os.environ.get("INITIAL_SCRAPE_HOURS", "1"))

client = TelegramClient(f"session/{SESSION_NAME}", API_ID, API_HASH)


async def get_active_groups(retries: int = 10, delay: int = 5) -> list[dict]:
    """
    Backend API dan faol guruhlar ro'yxatini oladi.
    Backend hali tayyor bo'lmasa (scraper undan oldin ko'tarilsa) qayta uradi.
    """
    for attempt in range(1, retries + 1):
        async with httpx.AsyncClient() as http:
            try:
                resp = await http.get(f"{BACKEND_URL}/api/internal/source-groups/", timeout=10)
                if resp.status_code == 200:
                    return resp.json()
                logger.warning(f"Guruhlar API javobi: {resp.status_code}")
            except Exception as e:
                logger.info(f"[{attempt}/{retries}] Backend hali tayyor emas ({e}), {delay}s kutiladi...")
        await asyncio.sleep(delay)
    logger.error("Backend'ga ulanib bo'lmadi — guruhlar olinmadi")
    return []


async def close_listing(source_group_id: int, message_id: int):
    """E'longa 'yopildi' reply kelganda — original e'lonni arxivlaydi."""
    async with httpx.AsyncClient() as http:
        try:
            resp = await http.post(
                f"{BACKEND_URL}/api/cargo/close/",
                json={"source_group": source_group_id, "telegram_message_id": message_id},
                timeout=10,
            )
            if resp.status_code == 200 and resp.json().get("closed"):
                logger.info(f"E'lon yopildi (reply orqali): msg_id={message_id}")
        except Exception as e:
            logger.error(f"E'lonni yopishda xato: {e}")


def is_close_reply(text: str) -> bool:
    """Reply matni yuk yopilgani/ketganini bildiradimi."""
    if not text:
        return False
    low = text.lower()
    return any(w in low for w in CLOSE_WORDS)


def is_quality_listing(parsed: dict) -> bool:
    """
    Faqat sifatli e'lonni qabul qiladi:
    - haqiqiy yuk e'loni bo'lishi
    - yo'nalish (origin) bo'lishi
    - yuk turi VA mashina turi aniqlangan bo'lishi (foydalanuvchi talabi:
      nomsiz/mashinasiz e'lon saqlanmaydi)
    """
    if not parsed.get("is_cargo_listing"):
        return False
    if not (parsed.get("origin_region") or "").strip():
        return False
    if not (parsed.get("cargo_type") or "").strip():
        return False
    if not (parsed.get("vehicle_type") or "").strip():
        return False
    return True


async def save_cargo_listing(data: dict, group_id: int, message_id: int, posted_at: datetime, raw_text: str):
    """Parse qilingan e'lonni backend orqali bazaga saqlaydi."""
    payload = {
        "source_group": group_id,
        "telegram_message_id": message_id,
        "raw_text": raw_text,
        "content_hash": content_hash(raw_text),
        "origin_region": data.get("origin_region") or "",
        "destination_region": data.get("destination_region"),
        "cargo_type": data.get("cargo_type") or "",
        "cargo_weight_kg": data.get("cargo_weight_kg"),
        "cargo_volume_m3": data.get("cargo_volume_m3"),
        "vehicle_type": data.get("vehicle_type"),
        "price": data.get("price"),
        "contact_info": data.get("contact_info"),
        "posted_at": posted_at.isoformat(),
        "ai_parsed": True,
        "ai_confidence": data.get("confidence", 0.0),
    }
    async with httpx.AsyncClient() as http:
        try:
            resp = await http.post(
                f"{BACKEND_URL}/api/cargo/create/",
                json=payload,
                timeout=15,
            )
            if resp.status_code == 201:
                logger.info(f"E'lon saqlandi: {data.get('origin_region')} → {data.get('destination_region')}")
            elif resp.status_code == 200:
                logger.debug("Takror e'lon (allaqachon bor) — o'tkazib yuborildi")
            else:
                logger.warning(f"Saqlash muvaffaqiyatsiz ({resp.status_code}): {resp.text[:200]}")
        except Exception as e:
            logger.error(f"E'lonni saqlashda xato: {e}")


async def process_message(event, source_group_id: int):
    """Yangi xabarni AI orqali parse qilib bazaga yozadi."""
    text = event.message.text or event.message.message
    if not text or len(text.strip()) < 20:
        return

    stats.total += 1

    # Arzon pre-filtr: yuk e'loniga o'xshamasa OpenAI'ga umuman yubormaymiz
    if not looks_like_cargo(text):
        stats.prefilter_rejected += 1
        return

    # Takror e'lon (so'zma-so'z bir xil): AI'ga yubormaymiz (OpenAI tejaladi)
    if recent_hashes.seen(content_hash(text)):
        stats.exact_dup_rejected += 1
        logger.debug("Takror e'lon — AI'ga yuborilmadi")
        return

    # Qayta post (telefon+yo'nalish oynasi ichida, matn biroz o'zgargan bo'lsa ham)
    if is_repost(text):
        stats.repost_rejected += 1
        logger.debug("Qayta post (telefon+yo'nalish) — AI'ga yuborilmadi")
        return

    stats.ai_sent += 1
    logger.debug(f"Xabar parse qilinmoqda: {text[:80]}...")
    parsed = parse_cargo_message(text)

    if not is_quality_listing(parsed):
        return

    posted_at = event.message.date
    if posted_at.tzinfo is None:
        posted_at = posted_at.replace(tzinfo=timezone.utc)

    await save_cargo_listing(
        data=parsed,
        group_id=source_group_id,
        message_id=event.message.id,
        posted_at=posted_at,
        raw_text=text,
    )


async def initial_scrape(group_chat_id: int, source_group_id: int, hours: int = INITIAL_SCRAPE_HOURS):
    """Guruhning faqat oxirgi `hours` soatlik xabarlarini o'qib bazani to'ldiradi."""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
    logger.info(f"Boshlang'ich scraping: chat_id={group_chat_id}, oxirgi {hours} soat (>= {cutoff:%Y-%m-%d %H:%M} UTC)")
    count = 0
    try:
        # iter_messages yangidan eskiga qarab beradi — cutoff'dan eskiga yetganda to'xtaymiz
        async for message in client.iter_messages(group_chat_id):
            posted_at = message.date
            if posted_at.tzinfo is None:
                posted_at = posted_at.replace(tzinfo=timezone.utc)

            # 1 soatdan eski xabarga yetdik — bu guruhni to'xtatamiz
            if posted_at < cutoff:
                break

            text = message.text or message.message
            if not text or len(text.strip()) < 20:
                continue

            # Pre-filtr: AI'ga yuborishdan oldin arzon tekshiruv
            if not looks_like_cargo(text):
                continue

            # Takror e'lon (so'zma-so'z bir xil): AI'ga yubormaymiz (OpenAI tejaladi)
            if recent_hashes.seen(content_hash(text)):
                continue

            # Qayta post (telefon+yo'nalish oynasi ichida, matn biroz o'zgargan bo'lsa ham)
            if is_repost(text):
                continue

            parsed = parse_cargo_message(text)
            if not is_quality_listing(parsed):
                continue

            await save_cargo_listing(
                data=parsed,
                group_id=source_group_id,
                message_id=message.id,
                posted_at=posted_at,
                raw_text=text,
            )
            count += 1
            await asyncio.sleep(0.5)  # Rate limiting

    except FloodWaitError as e:
        logger.warning(f"FloodWait: {e.seconds} soniya kutiladi")
        await asyncio.sleep(e.seconds)
    except ChannelPrivateError:
        logger.error(f"Guruhga kirish yo'q: {group_chat_id}")
    except Exception as e:
        logger.error(f"Boshlang'ich scraping xatosi: {e}")

    logger.info(f"Boshlang'ich scraping tugadi (chat_id={group_chat_id}): {count} e'lon saqlandi")


async def main():
    logger.info("Scraper ishga tushmoqda...")
    await client.start()
    logger.info("Telegram ga ulandi.")

    groups = await get_active_groups()
    if not groups:
        logger.warning("Faol guruhlar topilmadi. Admin panelida guruh qo'shing.")

    group_map = {g["telegram_chat_id"]: g["id"] for g in groups}

    # Boshlang'ich yig'ish: har bir guruhdan faqat oxirgi INITIAL_SCRAPE_HOURS soatlik xabarlar
    logger.info(f"Boshlang'ich yig'ish boshlanmoqda (oxirgi {INITIAL_SCRAPE_HOURS} soat)...")
    for chat_id, source_id in group_map.items():
        await initial_scrape(chat_id, source_id, hours=INITIAL_SCRAPE_HOURS)
    logger.info("Boshlang'ich yig'ish tugadi. Real-vaqt kuzatuviga o'tilmoqda.")

    # chats= filtrisiz — HAMMA yangi xabarni qabul qilamiz, keyin group_map bo'yicha
    # filtrlamiz (Telethon kanal ID'larini chats= da ishonchsiz resolve qiladi)
    @client.on(events.NewMessage())
    async def new_message_handler(event):
        chat_id = event.chat_id
        source_id = group_map.get(chat_id)
        if source_id is None:
            return  # kuzatilmaydigan chat

        # E'longa "yopildi/tushdi/ketdi" reply -> original e'lonni arxivlaymiz
        reply_id = event.reply_to_msg_id
        if reply_id and is_close_reply(event.message.text or event.message.message):
            await close_listing(source_id, reply_id)
            return

        logger.info(f"[REAL-TIME] Yangi xabar: chat_id={chat_id}")
        try:
            await process_message(event, source_id)
        except FloodWaitError as e:
            logger.warning(f"FloodWait: {e.seconds}s")
            await asyncio.sleep(e.seconds)
        except Exception as e:
            logger.error(f"Xabar ishlov berishda xato: {e}")

    logger.info(f"Kuzatilyapti: {len(group_map)} ta guruh: {list(group_map.keys())}")
    asyncio.create_task(stats_reporter())
    await client.run_until_disconnected()


if __name__ == "__main__":
    asyncio.run(main())
