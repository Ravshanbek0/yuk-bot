UZBEKISTAN_REGIONS = [
    "Toshkent", "Samarqand", "Buxoro", "Andijon", "Farg'ona",
    "Namangan", "Qashqadaryo", "Surxondaryo", "Xorazm", "Navoiy",
    "Jizzax", "Sirdaryo", "Qoraqalpog'iston",
]

INTERNATIONAL_REGIONS = [
    "Rossiya", "Qozog'iston", "Turkiya", "Xitoy", "Afgʻoniston",
    "Tojikiston", "Qirgʻiziston", "Ozarbayjon", "Gruziya",
]

ALL_REGIONS = UZBEKISTAN_REGIONS + INTERNATIONAL_REGIONS

# Normalizatsiya: barcha variantlar → standart nom
REGION_ALIASES = {
    "toshkent shahri": "Toshkent",
    "toshkent sh": "Toshkent",
    "tashkent": "Toshkent",
    "samarkand": "Samarqand",
    "bukhara": "Buxoro",
    "andijan": "Andijon",
    "fergana": "Farg'ona",
    "farghona": "Farg'ona",
    "farghana": "Farg'ona",
    "kashkadarya": "Qashqadaryo",
    "karshi": "Qashqadaryo",
    "surkhandarya": "Surxondaryo",
    "termiz": "Surxondaryo",
    "khorezm": "Xorazm",
    "urganch": "Xorazm",
    "karakalpakstan": "Qoraqalpog'iston",
    "nukus": "Qoraqalpog'iston",
    "russia": "Rossiya",
    "rf": "Rossiya",
    "kazakhstan": "Qozog'iston",
    "almaty": "Qozog'iston",
    "astana": "Qozog'iston",
    "turkey": "Turkiya",
    "istanbul": "Turkiya",
    "china": "Xitoy",
    "afghanistan": "Afgʻoniston",
}

VEHICLE_TYPES = [
    "tent",
    "izoterma",
    "refrijerator",
    "manipulyator",
    "bortli",
    "yopiq furgon",
    "konteyner",
    "avtovozon",
    "qo'ychi",
    "tsisterna",
    "platforma",
    "lowboy",
    "minivon",
    "gazel",
]

CARGO_TYPES = [
    "sement",
    "g'isht",
    "qum",
    "shag'al",
    "temir",
    "metal",
    "mebel",
    "oziq-ovqat",
    "qishloq xo'jaligi",
    "elektronika",
    "kiyim-kechak",
    "kimyoviy mahsulot",
    "qurilish materiallari",
    "yog'och",
    "don",
    "paxta",
    "polietilen",
    "avtomobil",
    "uskunalar",
    "uy-ro'zg'or buyumlari",
]


def normalize_region(text: str) -> str:
    """Berilgan matnni standart region nomiga aylantiradi."""
    if not text:
        return text
    lower = text.strip().lower()
    return REGION_ALIASES.get(lower, text.strip())


# Mashina turi normalizatsiyasi: kalit so'z (eng spetsifikdan umumiyga) -> standart nom.
# "Фура", "Fura tent", "tent fura" kabi har xil yozuvlar bitta standart turga keladi.
VEHICLE_KEYWORDS = [
    (("refrijerator", "refrigerator", "refrij", "izoterma", "izoterm", "ref ", " ref", "холодиль"), "Refrijerator"),
    (("manipulyator", "manipul", "кран"), "Manipulyator"),
    (("avtovoz", "avtovozon", "автовоз"), "Avtovoz"),
    (("konteyner", "контейнер"), "Konteyner"),
    (("tsisterna", "цистерна", "bochka"), "Tsisterna"),
    (("platforma", "площадка", "ploshadka", "trал", "tral", "lowboy"), "Platforma"),
    (("isuzu", "исузу"), "Isuzu"),
    (("kamaz", "камаз"), "Kamaz"),
    (("gazel", "газель", "gazzel"), "Gazel"),
    (("chakman", "чакман"), "Chakman"),
    (("mega", "мега"), "Mega"),
    (("paravoz", "паровоз"), "Paravoz"),
    (("bortli", "bort", "борт"), "Bortli"),
    (("furgon", "фургон"), "Furgon"),
    (("tent", "тент"), "Tent"),
    (("fura", "фура"), "Fura"),
]


def normalize_vehicle(text: str) -> str:
    """
    Mashina turini standart nomga keltiradi.
    Standart turlardan biri topilmasa — bo'sh qaytaradi (axlat/buzuq matnlar
    filterni ifloslantirmasligi uchun). Bunday e'lonlar "mashina turi aniqlanmagan"
    bo'ladi va qidiruvda baribir ko'rsatiladi.
    """
    if not text:
        return ""
    low = " " + text.strip().lower() + " "
    for keywords, canonical in VEHICLE_KEYWORDS:
        for kw in keywords:
            if kw in low:
                return canonical
    return ""
