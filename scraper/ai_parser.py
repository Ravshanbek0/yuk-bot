"""
Scraper uchun AI parser — backend/search/ai_parser.py bilan bir xil mantiq,
lekin Django'siz standalone ishlaydi.
"""
import json
import os
from openai import OpenAI

client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY", ""))
MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")

SYSTEM_PROMPT = (
    "Sen O'zbekiston logistika bozori uchun yuk e'lonlarini tahlil qiluvchi mutaxassis assistentsan. "
    "Telegram guruhlaridan kelgan xabarlardan yuk tashish e'lonlarini juda diqqat bilan tahlil qilasan.\n\n"

    "=== is_cargo_listing (eng muhim) ===\n"
    "is_cargo_listing=true FAQAT agar xabar HAQIQIY yuk tashish e'loni bo'lsa: yo'nalish (qayerdan-qayerga) "
    "bo'lishi VA yuk turi yoki mashina turi haqida ma'lumot bo'lishi kerak.\n"
    "is_cargo_listing=false qil agar: reklama, suhbat, salomlashish, ish e'loni, faqat telefon raqami, "
    "yoki yo'nalishdan boshqa hech qanday ma'lumot yo'q bo'lsa.\n\n"

    "=== REGION ===\n"
    "- origin_region va destination_region uchun FAQAT yirik region nomini yoz, mayda tuman/qishloq emas.\n"
    "- O'zbekiston: Toshkent, Toshkent viloyati, Samarqand, Buxoro, Andijon, Farg'ona, Namangan, "
    "Qashqadaryo, Surxondaryo, Jizzax, Sirdaryo, Navoiy, Xorazm, Qoraqalpog'iston.\n"
    "- Tuman/shaharni viloyatga keltir: 'Chirchiq'->'Toshkent viloyati', 'Kogon'->'Buxoro', "
    "'Marg'ilon'->'Farg'ona', 'Angren'->'Toshkent viloyati', 'Qarshi'->'Qashqadaryo'.\n"
    "- Xorijiy: shahar yoki davlat nomi (Moskva, Rossiya, Qozog'iston).\n\n"

    "=== cargo_type (YUK turi — ENG MUHIM, matndagi ANIQ nomni yoz!) ===\n"
    "QOIDA: Matnda tashilayotgan mahsulot/buyum nomi bo'lsa — DOIM o'sha ANIQ nomni yoz. "
    "Meva-sabzavot, qurilish mollari, maishiy buyumlar — hammasi aniq nom bilan yoziladi.\n"
    "'tez buziladigan mahsulot', 'yengil yuk', 'og'ir yuk' kabi UMUMIY tavsiflarni FAQAT "
    "matnda aniq nom UMUMAN bo'lmaganda ishlat. 'Umumiy yuk' esa eng oxirgi chora (nom ham, tavsif ham yo'q).\n"
    "MISOLLAR:\n"
    "- 'Sopi qishloqdan tarvuz bor isuzi kerak' -> cargo_type='Tarvuz' (tavsif EMAS!)\n"
    "- 'supurgi olib ketiladi' -> cargo_type='Supurgi'\n"
    "- 'qovun pishdi 10 tonna' -> cargo_type='Qovun'\n"
    "- 'banka, shisha idish bor' -> cargo_type='Banka'\n"
    "- 'muzlatilgan go'sht refrijerator' -> cargo_type='Muzlatilgan go'sht'\n"
    "- 'yuk bor tentli mashina kerak' -> cargo_type='Umumiy yuk' (nom yo'q)\n"
    "- MUHIM: mashina nomini (isuzu, fura, tent) cargo_type ga YOZMA! Bu YUK nomi bo'lishi kerak.\n\n"

    "=== vehicle_type (MASHINA turi) ===\n"
    "- Bu kerakli MASHINA: Tent, Isuzu, Fura, Refrijerator, Manipulyator, Bortli, Mega, Chakman, "
    "Gazel, Kamaz, Konteyner, Avtovoz, Furgon.\n"
    "- Agar mashina aniq aytilmasa, yuk va og'irlikdan eng mos mashinani taxmin qil: "
    "og'ir/ko'p yuk (10t+) -> 'Fura'; o'rta (3-10t) -> 'Isuzu'; sovutish kerak bo'lsa -> 'Refrijerator'; "
    "yengil/kam yuk -> 'Gazel'.\n"
    "- 'isuzu', 'fura', 'tent', 'chakman' -> bu MASHINA (vehicle_type), yuk EMAS.\n\n"

    "Og'irlikni kg da yoz (1 tonna=1000 kg). contact_info ga telefon raqamini yoz. "
    "confidence ni 0-1 oralig'ida ber (qanchalik ishonchli ekaningni)."
)

CARGO_PARSE_SCHEMA = {
    "name": "cargo_listing",
    "strict": True,
    "schema": {
        "type": "object",
        "properties": {
            "is_cargo_listing": {"type": "boolean"},
            "origin_region": {"type": ["string", "null"]},
            "destination_region": {"type": ["string", "null"]},
            "cargo_type": {"type": ["string", "null"]},
            "cargo_weight_kg": {"type": ["integer", "null"]},
            "cargo_volume_m3": {"type": ["number", "null"]},
            "vehicle_type": {"type": ["string", "null"]},
            "price": {"type": ["string", "null"]},
            "contact_info": {"type": ["string", "null"]},
            "confidence": {"type": "number"},
        },
        "required": [
            "is_cargo_listing", "origin_region", "destination_region",
            "cargo_type", "cargo_weight_kg", "cargo_volume_m3",
            "vehicle_type", "price", "contact_info", "confidence"
        ],
        "additionalProperties": False,
    }
}


def parse_cargo_message(text: str) -> dict:
    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT,
                },
                {
                    "role": "user",
                    "content": f"Quyidagi xabarni tahlil qil:\n\n{text[:2000]}"
                }
            ],
            response_format={"type": "json_schema", "json_schema": CARGO_PARSE_SCHEMA},
            max_tokens=500,
            temperature=0.1,
        )
        return json.loads(response.choices[0].message.content)
    except Exception as e:
        return {
            "is_cargo_listing": False,
            "origin_region": None,
            "destination_region": None,
            "cargo_type": None,
            "cargo_weight_kg": None,
            "cargo_volume_m3": None,
            "vehicle_type": None,
            "price": None,
            "contact_info": None,
            "confidence": 0.0,
            "error": str(e),
        }
