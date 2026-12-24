"""Controlled vocabulary for what is carried and what carries it.

Cargo and truck types are stored as short codes, never as the free text a message
contained. That is a privacy decision as much as a data-quality one: a column that can
only hold one of these codes cannot hold a phone number or a name.

The keyword tables map the words people actually write (Uzbek Latin, Uzbek Cyrillic,
Russian, a little English) to a code. Unknown text becomes `other` for cargo and null
for trucks: the truck is never guessed.
"""

from collections.abc import Mapping

from django.db import models

from apps.geo.normalize import normalize_name


class CargoType(models.TextChoices):
    CEMENT = "cement"
    BUILDING_MATERIALS = "building_materials"
    GRAIN_FLOUR = "grain_flour"
    FRUIT_VEGETABLES = "fruit_vegetables"
    FOOD = "food"
    TEXTILES = "textiles"
    COTTON = "cotton"
    FURNITURE = "furniture"
    APPLIANCES = "appliances"
    HOUSEHOLD = "household"
    METAL = "metal"
    CHEMICALS = "chemicals"
    FERTILIZER = "fertilizer"
    FUEL = "fuel"
    VEHICLES_PARTS = "vehicles_parts"
    MACHINERY = "machinery"
    PACKAGING = "packaging"
    OTHER = "other"


class TruckType(models.TextChoices):
    FURA = "fura"  # tent semi-trailer, the standard long-haul truck
    REFRIGERATOR = "refrigerator"
    ISUZU = "isuzu"  # medium truck, about 5 t
    GAZEL = "gazel"  # light truck, about 1.5 t
    FLATBED = "flatbed"
    TANKER = "tanker"
    CONTAINER = "container"
    DUMP = "dump"
    VAN = "van"


# Keyword stems per code. A word matches a stem when it equals it, or starts with it if
# the stem has four or more letters (so "tentli" matches "tent", "yoqilg'isi" matches
# "yoqilg'i"). Short stems must match the whole word to avoid accidents like "un" in
# "universal". The order of the codes is the priority when one word fits several.
_CARGO_WORDS: Mapping[str, tuple[str, ...]] = {
    "fertilizer": (
        "o'g'it",
        "ўғит",
        "selitra",
        "селитра",
        "karbamid",
        "мочевина",
        "удобрен",
        "fertilizer",
        "urea",
    ),
    "cement": ("sement", "tsement", "цемент", "cement"),
    "fuel": (
        "yoqilg'i",
        "ёқилғи",
        "benzin",
        "бензин",
        "dizel",
        "дизель",
        "propan",
        "пропан",
        "neft",
        "нефть",
        "gaz",
        "газ",
        "топливо",
        "fuel",
        "diesel",
        "gasoline",
        "petrol",
    ),
    "cotton": ("paxta", "пахта", "хлопок", "хлопков", "cotton"),
    "grain_flour": (
        "bug'doy",
        "буғдой",
        "arpa",
        "арпа",
        "guruch",
        "гуруч",
        "un",
        "ун",
        "don",
        "дон",
        "makkajo'xori",
        "пшеница",
        "мука",
        "зерно",
        "ячмень",
        "рис",
        "крупа",
        "кукуруза",
        "wheat",
        "flour",
        "grain",
        "rice",
        "corn",
    ),
    "fruit_vegetables": (
        "meva",
        "мева",
        "sabzavot",
        "сабзавот",
        "olma",
        "олма",
        "uzum",
        "узум",
        "pomidor",
        "помидор",
        "kartoshka",
        "картошка",
        "piyoz",
        "пиёз",
        "sabzi",
        "сабзи",
        "qovun",
        "tarvuz",
        "anor",
        "овощи",
        "фрукты",
        "яблоки",
        "виноград",
        "картофель",
        "лук",
        "морковь",
        "дыня",
        "арбуз",
        "fruit",
        "vegetable",
        "apple",
        "grape",
        "tomato",
        "potato",
        "onion",
    ),
    "food": (
        "oziq",
        "озиқ",
        "ovqat",
        "овқат",
        "yog'",
        "ёғ",
        "shakar",
        "шакар",
        "makaron",
        "макарон",
        "konserva",
        "консерва",
        "продукты",
        "масло",
        "сахар",
        "консервы",
        "food",
        "sugar",
        "oil",
    ),
    "textiles": (
        "mato",
        "мато",
        "kiyim",
        "кийим",
        "to'qimachilik",
        "gazlama",
        "газлама",
        "trikotaj",
        "ткань",
        "одежда",
        "текстиль",
        "трикотаж",
        "textile",
        "fabric",
        "clothes",
        "clothing",
    ),
    "furniture": ("mebel", "мебель", "furniture"),
    "appliances": (
        "texnika",
        "техника",
        "elektronika",
        "электроника",
        "televizor",
        "телевизор",
        "konditsioner",
        "кондиционер",
        "kompyuter",
        "компьютер",
        "appliance",
        "electronics",
        "television",
    ),
    "household": (
        "ro'zg'or",
        "рўзғор",
        "buyum",
        "буюм",
        "ko'chish",
        "bagaj",
        "вещи",
        "переезд",
        "хозтовары",
        "household",
        "moving",
    ),
    "metal": (
        "metall",
        "металл",
        "armatura",
        "арматура",
        "quvur",
        "қувур",
        "temir",
        "темир",
        "труба",
        "швеллер",
        "балка",
        "steel",
        "metal",
        "rebar",
        "pipe",
        "iron",
    ),
    "chemicals": (
        "kimyo",
        "кимё",
        "химия",
        "химическ",
        "chemical",
    ),
    "vehicles_parts": (
        "ehtiyot",
        "эҳтиёт",
        "avto",
        "авто",
        "shina",
        "шина",
        "запчасти",
        "шины",
        "легковые",
        "tires",
        "parts",
        "vehicle",
    ),
    "machinery": (
        "uskuna",
        "ускуна",
        "stanok",
        "станок",
        "traktor",
        "трактор",
        "mexanizm",
        "оборудование",
        "экскаватор",
        "equipment",
        "machinery",
        "tractor",
    ),
    "packaging": (
        "qadoq",
        "қадоқ",
        "karton",
        "картон",
        "qog'oz",
        "қоғоз",
        "polietilen",
        "бумага",
        "упаковка",
        "пленка",
        "packaging",
        "paper",
        "cardboard",
    ),
    "building_materials": (
        "g'isht",
        "ғишт",
        "qum",
        "қум",
        "shag'al",
        "шағал",
        "taxta",
        "тахта",
        "laminat",
        "kafel",
        "plitka",
        "плитка",
        "qurilish",
        "қурилиш",
        "stroy",
        "строй",
        "kirpich",
        "кирпич",
        "beton",
        "shifer",
        "песок",
        "щебень",
        "доска",
        "брус",
        "brick",
        "sand",
        "gravel",
        "timber",
        "lumber",
        "tiles",
        "building",
    ),
}

_TRUCK_WORDS: Mapping[str, tuple[str, ...]] = {
    "refrigerator": (
        "ref",
        "реф",
        "refrij",
        "refrig",
        "рефриж",
        "рефка",
        "reefer",
        "muzlatgich",
        "холодильник",
    ),
    "tanker": ("sisterna", "цистерна", "tanker", "benzovoz", "бензовоз", "газовоз", "bochka"),
    "container": ("konteyner", "контейнер", "container"),
    "dump": ("samosval", "самосвал", "dump"),
    "van": ("furgon", "фургон", "van"),
    "isuzu": ("isuzu", "исузу"),
    "gazel": ("gazel", "газель", "gazelle"),
    "flatbed": (
        "ploshadka",
        "площад",
        "bort",
        "борт",
        "flatbed",
        "платформа",
    ),
    "fura": (
        "fura",
        "фура",
        "evrofura",
        "еврофура",
        "tent",
        "тент",
        "semi",
        "trailer",
        "полуприцеп",
    ),
}

_MIN_PREFIX_LENGTH = 4


def _compile(words: Mapping[str, tuple[str, ...]]) -> dict[str, tuple[str, ...]]:
    return {code: tuple(normalize_name(stem) for stem in stems) for code, stems in words.items()}


_CARGO_STEMS = _compile(_CARGO_WORDS)
_TRUCK_STEMS = _compile(_TRUCK_WORDS)


def _classify(text: str, table: Mapping[str, tuple[str, ...]]) -> str | None:
    """Return the first code whose stem matches a word of `text`, scanning words in order."""
    for word in normalize_name(text).split():
        for code, stems in table.items():
            for stem in stems:
                if word == stem or (len(stem) >= _MIN_PREFIX_LENGTH and word.startswith(stem)):
                    return code
    return None


def classify_cargo(text: str | None) -> CargoType:
    """Map the cargo words of a message to a cargo type; anything unknown is `other`."""
    code = _classify(text, _CARGO_STEMS) if text else None
    return CargoType(code) if code else CargoType.OTHER


def classify_truck(text: str | None) -> TruckType | None:
    """Map the truck words of a message to a truck type; unknown stays None, never guessed."""
    code = _classify(text, _TRUCK_STEMS) if text else None
    return TruckType(code) if code else None
