import asyncio
import logging
import os
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, BaseMiddleware
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.fsm.storage.memory import MemoryStorage
import api_client
from handlers import start, search, filter_search

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)


class AuthMiddleware(BaseMiddleware):
    """
    Har bir amalda foydalanuvchi tokenini yangilab, FSM state'ga yozadi.
    Shu tufayli token hech qachon eskirmaydi — bot 401 olmaydi.
    """
    async def __call__(self, handler, event, data):
        user = data.get("event_from_user")
        state = data.get("state")
        if user and not user.is_bot and state is not None:
            token, profile = await api_client.get_token({
                "id": user.id,
                "first_name": user.first_name or "",
                "last_name": user.last_name or "",
                "username": user.username or "",
            })
            if token:
                cur = await state.get_data()
                # Profil registratsiya holatini saqlaymiz (telefon ulaganini yo'qotmaslik)
                merged_profile = {**(profile or {}), **{k: v for k, v in cur.get("profile", {}).items() if k == "is_registered" and v}}
                await state.update_data(token=token, profile=merged_profile)
        return await handler(event, data)


async def main():
    bot_token = os.environ.get("BOT_TOKEN")
    if not bot_token:
        raise ValueError("BOT_TOKEN muhit o'zgaruvchisi topilmadi!")

    bot = Bot(token=bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=MemoryStorage())

    dp.message.middleware(AuthMiddleware())
    dp.callback_query.middleware(AuthMiddleware())

    dp.include_router(start.router)
    dp.include_router(search.router)
    dp.include_router(filter_search.router)

    logger.info("Bot ishga tushmoqda...")
    await dp.start_polling(bot, allowed_updates=["message", "callback_query"])


if __name__ == "__main__":
    asyncio.run(main())
