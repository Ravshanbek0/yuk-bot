"""
Telethon session faylini BIR MARTA yaratish uchun skript.
Bu skriptni LOKAL terminalda ishga tushiring (Docker'da emas), chunki
telefon raqami va Telegram kodini kiritish kerak.

Ishlatish:
    cd scraper
    python -m venv venv
    .\\venv\\Scripts\\pip install telethon python-dotenv
    .\\venv\\Scripts\\python create_session.py

Login bo'lgach `session/scraper_session.session` fayli yaratiladi.
Keyin Docker scraper shu fayldan foydalanadi (qayta kod kiritish shart emas).
"""
import os
from dotenv import load_dotenv
from telethon import TelegramClient

# Loyiha ildizidagi .env ni o'qiymiz
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

api_id = int(os.environ["TELETHON_API_ID"])
api_hash = os.environ["TELETHON_API_HASH"]
session_name = os.environ.get("TELETHON_SESSION_NAME", "scraper_session")

os.makedirs("session", exist_ok=True)

print("Telegram'ga ulanish... Telefon raqami va kod so'raladi.")
with TelegramClient(f"session/{session_name}", api_id, api_hash) as client:
    me = client.get_me()
    print(f"\n✅ Login muvaffaqiyatli: {me.first_name} (@{me.username}) — ID: {me.id}")
    print(f"Session fayl yaratildi: session/{session_name}.session")
    print("\nEndi siz a'zo bo'lgan guruhlar ro'yxati:")
    for dialog in client.iter_dialogs():
        if dialog.is_group or dialog.is_channel:
            print(f"  chat_id={dialog.id}  |  {dialog.title}")
