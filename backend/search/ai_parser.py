"""
Umumiy AI parsing moduli — scraper va backend uchun ishlatiladi.
OpenAI structured output orqali yuk e'lonlarini parse qiladi.
"""
import json
import os
from openai import OpenAI

client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY", ""))
MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")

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

SEARCH_PARSE_SCHEMA = {
    "name": "search_filters",
    "strict": True,
    "schema": {
        "type": "object",
        "properties": {
            "origin_region": {"type": ["string", "null"]},
            "destination_region": {"type": ["string", "null"]},
            "cargo_type": {"type": ["string", "null"]},
            "cargo_weight_kg": {"type": ["integer", "null"]},
            "min_weight": {"type": ["integer", "null"]},
            "max_weight": {"type": ["integer", "null"]},
            "vehicle_type": {"type": ["string", "null"]},
        },
        "required": [
            "origin_region", "destination_region", "cargo_type",
            "cargo_weight_kg", "min_weight", "max_weight", "vehicle_type"
        ],
        "additionalProperties": False,
    }
}


def parse_cargo_message(text: str) -> dict:
    """
    Telegram xabaridan yuk e'loni ma'lumotlarini ajratib oladi.
    """
    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Sen O'zbekiston logistika bozori uchun yuk e'lonlarini tahlil qiluvchi assistent. "
                        "Telegram guruhlaridan kelgan xabarlarda yuk tashish e'lonlarini aniqlaysan. "
                        "Regionlar uchun O'zbekiston viloyatlarini standart nomda yoz (Toshkent, Samarqand, Buxoro va h.k.). "
                        "Xorijiy mamlakatlar uchun ham standart nomdan foydalan. "
                        "Og'irlikni kg da yoz (1 tonna = 1000 kg). "
                        "Agar ma'lumot topilmasa — null qo'y."
                    )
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
        result = json.loads(response.choices[0].message.content)
        return result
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


def parse_search_query(text: str) -> dict:
    """
    Foydalanuvchi erkin matnidan qidiruv filterlarini ajratib oladi.
    """
    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Sen O'zbekiston logistika qidiruv tizimi uchun assistent. "
                        "Foydalanuvchi so'rovidan qidiruv filterlarini ajratib ol. "
                        "Regionlar uchun standart O'zbekiston viloyati nomini yoz. "
                        "Og'irlik diapazonini min_weight va max_weight sifatida kg da ko'rsat. "
                        "Masalan: '10 tonna' → min_weight: 9000, max_weight: 11000 (±10%). "
                        "Topilmagan maydonlar uchun null yoz."
                    )
                },
                {
                    "role": "user",
                    "content": text[:500]
                }
            ],
            response_format={"type": "json_schema", "json_schema": SEARCH_PARSE_SCHEMA},
            max_tokens=300,
            temperature=0.1,
        )
        result = json.loads(response.choices[0].message.content)
        return result
    except Exception as e:
        return {
            "origin_region": None,
            "destination_region": None,
            "cargo_type": None,
            "cargo_weight_kg": None,
            "min_weight": None,
            "max_weight": None,
            "vehicle_type": None,
            "error": str(e),
        }
