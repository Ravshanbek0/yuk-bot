import re
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
import api_client
from keyboards.main import results_kb, back_to_menu_kb, search_type_kb
from states import SearchStates

router = Router()
PAGE_SIZE = 5


def format_phone(contact: str) -> str:
    """Yopishib qolgan telefon raqamlarini ajratib, chiroyli formatga keltiradi."""
    if not contact:
        return "—"
    phones = []
    # Raqam bo'lmagan belgilar (., ,, /, probel) bo'yicha bo'lamiz
    for part in re.split(r"[^\d+]+", contact):
        digits = re.sub(r"\D", "", part)
        # 18 raqam = ikkita yopishган raqam bo'lishi mumkin — 9 talab bo'lamiz
        while len(digits) >= 9:
            d = digits[-9:]
            phones.append(f"+998 {d[0:2]} {d[2:5]} {d[5:7]} {d[7:9]}")
            digits = digits[:-9]
    if not phones:
        return contact.strip()
    # Takrorlarni olib tashlaymiz, tartibni saqlaymiz
    seen, uniq = set(), []
    for p in phones:
        if p not in seen:
            seen.add(p)
            uniq.append(p)
    return ", ".join(uniq)


def format_cargo_card(item: dict, index: int) -> str:
    origin = item.get("origin_region") or "—"
    dest = item.get("destination_region") or "—"
    cargo = item.get("cargo_type") or "—"
    weight = item.get("cargo_weight_kg")
    weight_str = f"{weight // 1000} tonna" if weight and weight >= 1000 else (f"{weight} kg" if weight else "—")
    vehicle = item.get("vehicle_type") or "—"
    price = item.get("price") or "Kelishiladi"
    contact = format_phone(item.get("contact_info"))
    time_ago = item.get("time_ago", "")

    return (
        f"📦 <b>#{index}</b>  {origin} → {dest}\n"
        f"   🏷 Yuk: {cargo}  |  ⚖️ {weight_str}\n"
        f"   🚛 Mashina: {vehicle}\n"
        f"   💰 Narx: {price}\n"
        f"   📞 Kontakt: <code>{contact}</code>\n"
        f"   🕐 {time_ago} oldin\n"
    )


@router.callback_query(F.data == "search_text")
async def search_text_start(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text(
        "📝 <b>Matn orqali qidiruv</b>\n\n"
        "So'rovingizni yozing. Masalan:\n"
        "<i>Toshkentdan Andijonga 10 tonna g'isht, tent kerak</i>\n\n"
        "Yoki: <i>Samarqanddan Rossiyaga, 15-20 tonna</i>",
        parse_mode="HTML",
        reply_markup=back_to_menu_kb(),
    )
    await state.set_state(SearchStates.waiting_text)
    await callback.answer()


@router.message(SearchStates.waiting_text)
async def handle_text_search(message: Message, state: FSMContext):
    text = message.text.strip()
    if len(text) < 5:
        await message.answer("⚠️ Qidiruv matni juda qisqa. Batafsilroq yozing.")
        return

    data = await state.get_data()
    token = data.get("token")

    loading_msg = await message.answer("⏳ Qidirilmoqda...")

    result = await api_client.ai_search_cargo(token, text)
    results = result.get("results", [])
    filters = result.get("parsed_filters", {})

    await state.update_data(search_results=results, search_page=0, search_text=text)
    await loading_msg.delete()

    if not results:
        await message.answer(
            "😔 <b>Natija topilmadi</b>\n\nBoshqa so'z bilan qidirib ko'ring.",
            parse_mode="HTML",
            reply_markup=search_type_kb(),
        )
        return

    filter_info = []
    if filters.get("origin_region"):
        filter_info.append(f"📍 Qayerdan: {filters['origin_region']}")
    if filters.get("destination_region"):
        filter_info.append(f"📍 Qayerga: {filters['destination_region']}")
    if filters.get("cargo_type"):
        filter_info.append(f"🏷 Yuk: {filters['cargo_type']}")
    if filters.get("vehicle_type"):
        filter_info.append(f"🚛 Mashina: {filters['vehicle_type']}")

    header = f"✅ <b>{len(results)} ta natija topildi</b>"
    if filter_info:
        header += "\n" + "\n".join(filter_info)
    header += "\n\n"

    page_results = results[:PAGE_SIZE]
    cards = header + "\n".join(
        format_cargo_card(item, i + 1) for i, item in enumerate(page_results)
    )

    await message.answer(
        cards,
        parse_mode="HTML",
        reply_markup=results_kb(0, len(results), PAGE_SIZE),
    )
    await state.set_state(None)


@router.callback_query(F.data.startswith("more:"))
async def load_more_results(callback: CallbackQuery, state: FSMContext):
    page = int(callback.data.split(":")[1])
    data = await state.get_data()
    results = data.get("search_results", [])

    start = page * PAGE_SIZE
    end = start + PAGE_SIZE
    page_results = results[start:end]

    if not page_results:
        await callback.answer("Boshqa natijalar yo'q.")
        return

    cards = f"📋 <b>{start + 1}–{min(end, len(results))} natijalar:</b>\n\n" + "\n".join(
        format_cargo_card(item, start + i + 1) for i, item in enumerate(page_results)
    )

    await callback.message.answer(
        cards,
        parse_mode="HTML",
        reply_markup=results_kb(page, len(results), PAGE_SIZE),
    )
    await callback.answer()
