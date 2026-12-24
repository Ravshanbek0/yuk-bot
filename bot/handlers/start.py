from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
import api_client
from keyboards.main import main_menu_kb, search_type_kb, phone_share_kb, remove_kb
from states import RegisterStates

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()

    user = message.from_user
    auth_data = await api_client.telegram_auth({
        "id": user.id,
        "first_name": user.first_name or "",
        "last_name": user.last_name or "",
        "username": user.username or "",
    })

    if auth_data:
        await state.update_data(
            token=auth_data["access"],
            profile=auth_data["profile"],
        )

    name = user.first_name or "Foydalanuvchi"
    await message.answer(
        f"Salom, <b>{name}</b>! 👋\n\n"
        "🚛 <b>Yuk Agregatori</b> — O'zbekiston bo'ylab yuk e'lonlarini real vaqtda yig'uvchi tizim.\n\n"
        "Yuzdan ortiq Telegram guruhlaridan yuk e'lonlari avtomatik to'planadi va siz uchun qidiruv osonlashadi.",
        parse_mode="HTML",
        reply_markup=main_menu_kb(),
    )


@router.callback_query(F.data == "main_menu")
async def back_to_main(callback: CallbackQuery, state: FSMContext):
    await state.set_state(None)
    await callback.message.edit_text(
        "🏠 <b>Bosh menyu</b>\n\nQidiruvni boshlang:",
        parse_mode="HTML",
        reply_markup=main_menu_kb(),
    )
    await callback.answer()


@router.callback_query(F.data == "start_search")
async def start_search(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    profile = data.get("profile", {})

    if not profile.get("is_registered"):
        await callback.message.edit_text(
            "📱 <b>Ro'yxatdan o'tish</b>\n\n"
            "Qidiruvdan foydalanish uchun telefon raqamingizni ulashing.\n"
            "Quyidagi tugmani bosing:",
            parse_mode="HTML",
        )
        await callback.message.answer(
            "👇 Telefon raqamingizni ulashing:",
            reply_markup=phone_share_kb(),
        )
        await state.set_state(RegisterStates.waiting_phone)
    else:
        await show_search_menu(callback.message)

    await callback.answer()


@router.message(RegisterStates.waiting_phone, F.contact)
async def handle_phone(message: Message, state: FSMContext):
    contact = message.contact
    if contact.user_id != message.from_user.id:
        await message.answer("⚠️ Iltimos, o'z telefon raqamingizni ulashing.")
        return

    data = await state.get_data()
    token = data.get("token")

    if token:
        await api_client.update_profile(token, contact.phone_number)

    await state.update_data(profile={**data.get("profile", {}), "is_registered": True})
    await message.answer("✅ Ro'yxatdan o'tdingiz!", reply_markup=remove_kb())
    await show_search_menu(message)
    await state.set_state(None)


async def show_search_menu(message: Message):
    await message.answer(
        "🔍 <b>Qidiruv usulini tanlang:</b>",
        parse_mode="HTML",
        reply_markup=search_type_kb(),
    )
