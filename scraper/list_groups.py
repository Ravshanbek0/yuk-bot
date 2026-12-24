"""
Authorized session bilan a'zo bo'lgan guruh/kanallarni ro'yxatlaydi.
Kod so'ramaydi — faqat o'qiydi. Natijani UTF-8 da groups.json ga yozadi.
"""
import os
import sys
import json
import asyncio
from dotenv import load_dotenv
from telethon import TelegramClient

# Windows konsolida emoji/kirill chiqishi uchun
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
api_id = int(os.environ["TELETHON_API_ID"])
api_hash = os.environ["TELETHON_API_HASH"]
session_name = os.environ.get("TELETHON_SESSION_NAME", "scraper_session")


async def main():
    client = TelegramClient(f"session/{session_name}", api_id, api_hash)
    await client.connect()
    if not await client.is_user_authorized():
        print("NOT_AUTHORIZED")
        await client.disconnect()
        return

    me = await client.get_me()
    groups = []
    async for dialog in client.iter_dialogs():
        if dialog.is_group or dialog.is_channel:
            groups.append({
                "chat_id": dialog.id,
                "kind": "kanal" if dialog.is_channel else "guruh",
                "title": dialog.title,
                "username": getattr(dialog.entity, "username", None),
            })

    out_path = os.path.join(os.path.dirname(__file__), "groups.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"account": me.first_name, "groups": groups}, f, ensure_ascii=False, indent=2)

    print(f"Akkaunt: {me.first_name}")
    print(f"Jami {len(groups)} ta guruh/kanal topildi. Ro'yxat: groups.json")
    await client.disconnect()


asyncio.run(main())
