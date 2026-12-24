from aiogram import Router, F
from aiogram.types import CallbackQuery
from aiogram.fsm.context import FSMContext
import api_client
from keyboards.main import regions_kb, list_kb, weight_kb, results_kb, back_to_menu_kb
from states import FilterStates
from handlers.search import format_cargo_card, PAGE_SIZE

router = Router()


@router.callback_query(F.data == "search_filter")
async def filter_start(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    token = data.get("token")
    regions = await api_client.get_origin_regions(token)

    await state.update_data(filter_origin=None, filter_dest=None, filter_cargo=None,
                             filter_vehicle=None, filter_min_w=None, filter_max_w=None)
    await state.set_state(FilterStates.origin)

    if not regions:
        await callback.message.edit_text(
            "😔 Hozircha bazada faol yuk e'lonlari yo'q. Birozdan keyin urinib ko'ring.",
            reply_markup=back_to_menu_kb(),
        )
        await callback.answer()
        return

    await callback.message.edit_text(
        "📍 <b>Qayerdan?</b>\nYo'nalish boshlanish nuqtasini tanlang:",
        parse_mode="HTML",
        reply_markup=regions_kb(regions, "origin", show_skip=False),
    )
    await callback.answer()


@router.callback_query(FilterStates.origin, F.data.startswith("origin:"))
async def filter_origin(callback: CallbackQuery, state: FSMContext):
    value = callback.data.split(":", 1)[1]
    origin = None if value == "skip" else value
    await state.update_data(filter_origin=origin)

    data = await state.get_data()
    token = data.get("token")
    # Faqat tanlangan origin'dan ketadigan manzillar
    regions = await api_client.get_destination_regions(token, origin or "")

    await state.set_state(FilterStates.destination)
    await callback.message.edit_text(
        f"📍 <b>Qayerga?</b>\n<i>{origin or 'Barcha'}dan</i> ketadigan manzillar:",
        parse_mode="HTML",
        reply_markup=regions_kb(regions, "dest", show_skip=True),
    )
    await callback.answer()


@router.callback_query(FilterStates.destination, F.data.startswith("dest:"))
async def filter_destination(callback: CallbackQuery, state: FSMContext):
    value = callback.data.split(":", 1)[1]
    dest = None if value == "skip" else value
    await state.update_data(filter_dest=dest)

    data = await state.get_data()
    token = data.get("token")
    # Tanlangan yo'nalishdagi mavjud yuk turlari
    cargo_types = await api_client.get_cargo_types(
        token, data.get("filter_origin") or "", dest or ""
    )

    await state.set_state(FilterStates.cargo_type)
    await callback.message.edit_text(
        "🏷 <b>Yuk turi?</b>",
        parse_mode="HTML",
        reply_markup=list_kb(cargo_types, "cargo"),
    )
    await callback.answer()


@router.callback_query(FilterStates.cargo_type, F.data.startswith("cargo:"))
async def filter_cargo_type(callback: CallbackQuery, state: FSMContext):
    value = callback.data.split(":", 1)[1]
    cargo = None if value == "skip" else value
    await state.update_data(filter_cargo=cargo)

    data = await state.get_data()
    token = data.get("token")
    # Tanlangan yo'nalish+yuk turidagi mavjud mashina turlari
    vehicle_types = await api_client.get_vehicle_types(
        token, data.get("filter_origin") or "", data.get("filter_dest") or "", cargo or ""
    )

    await state.set_state(FilterStates.vehicle_type)
    await callback.message.edit_text(
        "🚛 <b>Mashina turi?</b>",
        parse_mode="HTML",
        reply_markup=list_kb(vehicle_types, "vehicle"),
    )
    await callback.answer()


@router.callback_query(FilterStates.vehicle_type, F.data.startswith("vehicle:"))
async def filter_vehicle_type(callback: CallbackQuery, state: FSMContext):
    value = callback.data.split(":", 1)[1]
    await state.update_data(filter_vehicle=None if value == "skip" else value)

    await state.set_state(FilterStates.weight)
    await callback.message.edit_text(
        "⚖️ <b>Og'irlik diapazoni?</b>",
        parse_mode="HTML",
        reply_markup=weight_kb("weight"),
    )
    await callback.answer()


@router.callback_query(FilterStates.weight, F.data.startswith("weight:"))
async def filter_weight(callback: CallbackQuery, state: FSMContext):
    value = callback.data.split(":", 1)[1]
    min_w, max_w = value.split(":")

    await state.update_data(
        filter_min_w=None if min_w == "skip" else int(min_w),
        filter_max_w=None if max_w == "skip" or max_w == "0" else int(max_w),
    )

    data = await state.get_data()
    token = data.get("token")

    loading_msg = await callback.message.answer("⏳ Qidirilmoqda...")

    params = {
        "origin": data.get("filter_origin"),
        "destination": data.get("filter_dest"),
        "cargo_type": data.get("filter_cargo"),
        "vehicle_type": data.get("filter_vehicle"),
        "min_weight": data.get("filter_min_w"),
        "max_weight": data.get("filter_max_w"),
    }

    result = await api_client.search_cargo(token, params)

    if isinstance(result, dict) and "results" in result:
        results = result["results"]
    elif isinstance(result, list):
        results = result
    else:
        results = []

    await state.update_data(search_results=results, search_page=0)
    await loading_msg.delete()
    await state.set_state(None)

    filter_summary = []
    if params["origin"]:
        filter_summary.append(f"📍 {params['origin']}")
    if params["destination"]:
        filter_summary.append(f"→ {params['destination']}")
    if params["cargo_type"]:
        filter_summary.append(f"🏷 {params['cargo_type']}")

    if not results:
        await callback.message.answer(
            "😔 <b>Natija topilmadi</b>\n\nBoshqa filterlar bilan qidirib ko'ring.",
            parse_mode="HTML",
            reply_markup=back_to_menu_kb(),
        )
        await callback.answer()
        return

    header = f"✅ <b>{len(results)} ta natija</b>  " + "  ".join(filter_summary) + "\n\n"
    page_results = results[:PAGE_SIZE]
    cards = header + "\n".join(
        format_cargo_card(item, i + 1) for i, item in enumerate(page_results)
    )

    await callback.message.answer(
        cards,
        parse_mode="HTML",
        reply_markup=results_kb(0, len(results), PAGE_SIZE),
    )
    await callback.answer()
