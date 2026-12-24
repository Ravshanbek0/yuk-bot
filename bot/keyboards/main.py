import os
from aiogram.types import (
    InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove, WebAppInfo
)
from aiogram.utils.keyboard import InlineKeyboardBuilder

WEBAPP_URL = os.environ.get("WEBAPP_URL", "")


def main_menu_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🔍 Qidiruvni boshlash", callback_data="start_search")
    # Web App tugmasi — faqat public HTTPS URL bo'lganda (Telegram talabi)
    if WEBAPP_URL.startswith("https://"):
        builder.button(text="🌐 Web App'da ochish", web_app=WebAppInfo(url=WEBAPP_URL))
    builder.adjust(1)
    return builder.as_markup()


def search_type_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="📝 Matn orqali qidirish", callback_data="search_text")
    builder.button(text="🎯 Filter orqali qidirish", callback_data="search_filter")
    builder.adjust(1)
    return builder.as_markup()


def phone_share_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="📱 Telefon raqamni ulashish", request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def remove_kb() -> ReplyKeyboardRemove:
    return ReplyKeyboardRemove()


def regions_kb(regions: list[str], callback_prefix: str, show_skip: bool = True) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for region in regions[:20]:
        builder.button(text=region, callback_data=f"{callback_prefix}:{region}")
    if show_skip:
        builder.button(text="⏭ O'tkazib yuborish", callback_data=f"{callback_prefix}:skip")
    builder.adjust(2)
    return builder.as_markup()


def list_kb(items: list[str], callback_prefix: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for item in items[:16]:
        builder.button(text=item, callback_data=f"{callback_prefix}:{item}")
    builder.button(text="⏭ O'tkazib yuborish", callback_data=f"{callback_prefix}:skip")
    builder.adjust(2)
    return builder.as_markup()


def weight_kb(callback_prefix: str = "weight") -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    ranges = [
        ("0–5 tonna", "0:5000"),
        ("5–10 tonna", "5000:10000"),
        ("10–20 tonna", "10000:20000"),
        ("20+ tonna", "20000:0"),
        ("⏭ O'tkazib yuborish", "skip:skip"),
    ]
    for label, value in ranges:
        builder.button(text=label, callback_data=f"{callback_prefix}:{value}")
    builder.adjust(2)
    return builder.as_markup()


def results_kb(page: int, total: int, page_size: int = 5) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if (page + 1) * page_size < total:
        builder.button(text="📄 Ko'proq ko'rsatish", callback_data=f"more:{page + 1}")
    builder.button(text="🔄 Yangi qidiruv", callback_data="start_search")
    builder.adjust(1)
    return builder.as_markup()


def back_to_menu_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🏠 Bosh menyu", callback_data="main_menu")
    return builder.as_markup()
