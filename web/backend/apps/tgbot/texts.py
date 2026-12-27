"""What the bot says, in the site's three languages.

The labels for cargo and truck types are the ones in the frontend's i18n files
(`src/i18n/*.ts`); a test fails if a type is added to the vocabulary without a label here.
Uzbek is the default, as on the site; the language of a message is the sender's Telegram
language when it is one of the three.
"""

from collections.abc import Mapping

DEFAULT_LANGUAGE = "uz"
LANGUAGES = ("uz", "ru", "en")


def pick_language(code: object) -> str:
    """`language_code` of a Telegram user ("ru", "en-US", ...) to one of our languages."""
    if isinstance(code, str):
        short = code.lower().split("-")[0]
        if short in LANGUAGES:
            return short
    return DEFAULT_LANGUAGE


MESSAGES: Mapping[str, Mapping[str, str]] = {
    "uz": {
        "demo": "Demo maʼlumotlar: sunʼiy yaratilgan, haqiqiy yuklar emas.",
        "commands": (
            "/loads — oxirgi yuklar\n"
            "/loads Toshkent - Samarqand — yoʻnalish boʻyicha\n"
            "/loads Toshkent — shu yerdan chiqadigan yuklar"
        ),
        "intro": (
            "<b>Live Freight Map</b> — demo bot.\n"
            "Oʻzbekiston boʻylab yuklarning jonli xaritasi: pastdagi tugma uni shu yerning "
            "oʻzida ochadi."
        ),
        "open_map": "Xaritani ochish",
        "open_map_all": "Hammasini xaritada koʻrish",
        "title": "Oxirgi yuklar",
        "title_route": "Yuklar",
        "none": "Hozircha mos yuk yoʻq.",
        "place_not_found": "Joy topilmadi. Masalan: /loads Toshkent - Samarqand",
        "now": "hozir",
        "minutes": "{n} daq oldin",
        "hours": "{n} soat oldin",
        "days": "{n} kun oldin",
        "negotiable": "kelishiladi",
        "tons": "t",
    },
    "ru": {
        "demo": "Демо-данные: сгенерированы, это не настоящие грузы.",
        "commands": (
            "/loads — последние грузы\n"
            "/loads Ташкент - Самарканд — по направлению\n"
            "/loads Ташкент — грузы из этого города"
        ),
        "intro": (
            "<b>Live Freight Map</b> — демо-бот.\n"
            "Живая карта грузов по Узбекистану: кнопка ниже открывает её прямо здесь."
        ),
        "open_map": "Открыть карту",
        "open_map_all": "Все грузы на карте",
        "title": "Последние грузы",
        "title_route": "Грузы",
        "none": "Подходящих грузов пока нет.",
        "place_not_found": "Место не найдено. Например: /loads Ташкент - Самарканд",
        "now": "сейчас",
        "minutes": "{n} мин назад",
        "hours": "{n} ч назад",
        "days": "{n} дн. назад",
        "negotiable": "договорная",
        "tons": "т",
    },
    "en": {
        "demo": "Demo data: generated, not real loads.",
        "commands": (
            "/loads — the latest loads\n"
            "/loads Tashkent - Samarkand — by route\n"
            "/loads Tashkent — loads leaving that place"
        ),
        "intro": (
            "<b>Live Freight Map</b> — demo bot.\n"
            "A live map of freight loads across Uzbekistan: the button below opens it right here."
        ),
        "open_map": "Open the map",
        "open_map_all": "See them all on the map",
        "title": "Latest loads",
        "title_route": "Loads",
        "none": "No matching loads right now.",
        "place_not_found": "Place not found. For example: /loads Tashkent - Samarkand",
        "now": "just now",
        "minutes": "{n} min ago",
        "hours": "{n} h ago",
        "days": "{n} d ago",
        "negotiable": "negotiable",
        "tons": "t",
    },
}

CARGO: Mapping[str, Mapping[str, str]] = {
    "uz": {
        "cement": "Sement",
        "building_materials": "Qurilish mollari",
        "grain_flour": "Don va un",
        "fruit_vegetables": "Meva-sabzavot",
        "food": "Oziq-ovqat",
        "textiles": "Matolar",
        "cotton": "Paxta",
        "furniture": "Mebel",
        "appliances": "Maishiy texnika",
        "household": "Uy-roʻzgʻor buyumlari",
        "metal": "Metall",
        "chemicals": "Kimyoviy moddalar",
        "fertilizer": "Oʻgʻit",
        "fuel": "Yoqilgʻi",
        "vehicles_parts": "Avto ehtiyot qismlar",
        "machinery": "Uskuna",
        "packaging": "Qadoqlash",
        "other": "Boshqa yuk",
    },
    "ru": {
        "cement": "Цемент",
        "building_materials": "Стройматериалы",
        "grain_flour": "Зерно и мука",
        "fruit_vegetables": "Овощи и фрукты",
        "food": "Продукты питания",
        "textiles": "Текстиль",
        "cotton": "Хлопок",
        "furniture": "Мебель",
        "appliances": "Бытовая техника",
        "household": "Товары для дома",
        "metal": "Металл",
        "chemicals": "Химические вещества",
        "fertilizer": "Удобрения",
        "fuel": "Топливо",
        "vehicles_parts": "Автозапчасти",
        "machinery": "Оборудование",
        "packaging": "Упаковка",
        "other": "Прочий груз",
    },
    "en": {
        "cement": "Cement",
        "building_materials": "Building materials",
        "grain_flour": "Grain and flour",
        "fruit_vegetables": "Fruit and vegetables",
        "food": "Food",
        "textiles": "Textiles",
        "cotton": "Cotton",
        "furniture": "Furniture",
        "appliances": "Appliances",
        "household": "Household goods",
        "metal": "Metal",
        "chemicals": "Chemicals",
        "fertilizer": "Fertilizer",
        "fuel": "Fuel",
        "vehicles_parts": "Vehicle parts",
        "machinery": "Machinery",
        "packaging": "Packaging",
        "other": "Other cargo",
    },
}

TRUCK: Mapping[str, Mapping[str, str]] = {
    "uz": {
        "fura": "Fura",
        "refrigerator": "Refrijerator",
        "isuzu": "Isuzu",
        "gazel": "Gazel",
        "flatbed": "Ploshadka",
        "tanker": "Sisterna",
        "container": "Konteyner",
        "dump": "Samosval",
        "van": "Furgon",
    },
    "ru": {
        "fura": "Фура",
        "refrigerator": "Рефрижератор",
        "isuzu": "Isuzu",
        "gazel": "Газель",
        "flatbed": "Бортовой",
        "tanker": "Цистерна",
        "container": "Контейнеровоз",
        "dump": "Самосвал",
        "van": "Фургон",
    },
    "en": {
        "fura": "Semi-trailer",
        "refrigerator": "Refrigerated",
        "isuzu": "Isuzu",
        "gazel": "Gazelle",
        "flatbed": "Flatbed",
        "tanker": "Tanker",
        "container": "Container",
        "dump": "Dump truck",
        "van": "Van",
    },
}
