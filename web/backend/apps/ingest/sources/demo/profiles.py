"""What the demo freight looks like: cargo, trucks, prices, and when posts arrive.

Every number here shapes a believable demo. None of them is a statistic about real
freight, and nothing in the product may present them as one (brief rule 4).
"""

from dataclasses import dataclass
from typing import Final

# Message styles: how a dispatcher writes. Latin Uzbek, Cyrillic Uzbek, Russian.
STYLES: Final = ("uz_latn", "uz_cyrl", "ru")
STYLE_WEIGHTS: Final = (50, 20, 30)

# Local (Asia/Tashkent) rhythm of the week and of the day. Monday is index 0.
WEEKDAY_FACTOR: Final = (1.10, 1.15, 1.15, 1.10, 0.95, 0.70, 0.50)
HOUR_WEIGHTS: Final = (
    0.2, 0.2, 0.2, 0.2, 0.3, 0.6, 1.0, 2.5, 4.0, 5.0, 5.5, 5.0,
    4.0, 4.5, 5.0, 5.0, 4.5, 4.0, 3.0, 2.5, 2.0, 1.5, 1.0, 0.5,
)  # fmt: skip


@dataclass(frozen=True)
class CargoProfile:
    code: str  # a value of CargoType
    share: float
    trucks: tuple[tuple[str, float], ...]  # (TruckType value, probability weight)
    uz_latn: tuple[str, ...]
    uz_cyrl: tuple[str, ...]
    ru: tuple[str, ...]
    m3_per_ton: tuple[float, float]  # how bulky it is, for the optional volume

    def words(self, style: str) -> tuple[str, ...]:
        return {"uz_latn": self.uz_latn, "uz_cyrl": self.uz_cyrl, "ru": self.ru}[style]


CARGO: Final = (
    CargoProfile("cement", 8, (("fura", 6), ("flatbed", 2.5), ("isuzu", 1.5)),
                 ("Sement", "Tsement"), ("Цемент",), ("Цемент", "Цемент в мешках"), (0.7, 1.0)),
    CargoProfile("building_materials", 14, (("fura", 3), ("flatbed", 3), ("dump", 2), ("isuzu", 2)),
                 ("G'isht", "Qum", "Shag'al", "Qurilish mollari", "Taxta"),
                 ("Ғишт", "Қум", "Шағал", "Қурилиш моллари", "Тахта"),
                 ("Кирпич", "Песок", "Щебень", "Стройматериалы", "Доска"), (0.8, 1.6)),
    CargoProfile("grain_flour", 8, (("fura", 5.5), ("flatbed", 2), ("dump", 1.5), ("isuzu", 1)),
                 ("Bug'doy", "Un", "Arpa", "Guruch"), ("Буғдой", "Ун", "Арпа", "Гуруч"),
                 ("Пшеница", "Мука", "Ячмень", "Рис"), (1.2, 1.8)),
    CargoProfile("fruit_vegetables", 12,
                 (("refrigerator", 4.5), ("fura", 3.5), ("isuzu", 1.2), ("gazel", 0.8)),
                 ("Meva-sabzavot", "Olma", "Uzum", "Pomidor", "Kartoshka", "Piyoz"),
                 ("Мева-сабзавот", "Олма", "Узум", "Помидор", "Картошка", "Пиёз"),
                 ("Овощи", "Фрукты", "Яблоки", "Виноград", "Помидоры", "Картофель", "Лук"),
                 (2.0, 4.0)),
    CargoProfile("food", 9, (("fura", 3.5), ("refrigerator", 2.5), ("isuzu", 2.5), ("gazel", 1.5)),
                 ("Oziq-ovqat", "Yog'", "Shakar", "Makaron", "Konserva"),
                 ("Озиқ-овқат", "Ёғ", "Шакар", "Макарон", "Консерва"),
                 ("Продукты", "Масло", "Сахар", "Макароны", "Консервы"), (1.5, 3.0)),
    CargoProfile("textiles", 6, (("fura", 5), ("isuzu", 2.5), ("gazel", 2.5)),
                 ("Mato", "Kiyim-kechak", "Gazlama"), ("Мато", "Кийим-кечак", "Газлама"),
                 ("Ткань", "Одежда", "Текстиль"), (4.0, 8.0)),
    CargoProfile("cotton", 4, (("fura", 6), ("flatbed", 2.5), ("isuzu", 1.5)),
                 ("Paxta", "Paxta tolasi"), ("Пахта", "Пахта толаси"),
                 ("Хлопок", "Хлопковое волокно"), (4.0, 7.0)),
    CargoProfile("furniture", 5, (("isuzu", 3.5), ("gazel", 2.5), ("fura", 3), ("van", 1)),
                 ("Mebel",), ("Мебель",), ("Мебель",), (5.0, 9.0)),
    CargoProfile("appliances", 5, (("fura", 3.5), ("isuzu", 3), ("gazel", 2), ("van", 1.5)),
                 ("Maishiy texnika", "Elektronika", "Televizor"),
                 ("Маиший техника", "Электроника", "Телевизор"),
                 ("Бытовая техника", "Электроника", "Телевизоры"), (4.0, 8.0)),
    CargoProfile("household", 3, (("gazel", 4.5), ("isuzu", 3.5), ("van", 2)),
                 ("Uy-ro'zg'or buyumlari", "Ro'zg'or buyumlari"), ("Рўзғор буюмлари",),
                 ("Вещи", "Домашние вещи", "Переезд"), (5.0, 9.0)),
    CargoProfile("metal", 8, (("flatbed", 4), ("fura", 3), ("container", 1), ("dump", 1)),
                 ("Metall", "Armatura", "Quvur", "Temir"), ("Металл", "Арматура", "Қувур", "Темир"),
                 ("Металл", "Арматура", "Труба", "Металлопрокат"), (0.3, 0.8)),
    CargoProfile("chemicals", 3, (("fura", 5), ("tanker", 2.5), ("container", 2.5)),
                 ("Kimyoviy mahsulot", "Kimyo"), ("Кимёвий маҳсулот",),
                 ("Химия", "Химическая продукция"), (1.0, 2.0)),
    CargoProfile("fertilizer", 4, (("fura", 5), ("flatbed", 3), ("dump", 2)),
                 ("O'g'it", "Mineral o'g'it", "Selitra"), ("Ўғит", "Минерал ўғит", "Селитра"),
                 ("Удобрение", "Селитра", "Мочевина"), (0.9, 1.4)),
    CargoProfile("fuel", 4, (("tanker", 10),),
                 ("Benzin", "Dizel", "Propan", "Yoqilg'i"),
                 ("Бензин", "Дизель", "Пропан", "Ёқилғи"),
                 ("Бензин", "Дизель", "Пропан", "Топливо"), (1.2, 1.5)),
    CargoProfile("vehicles_parts", 3, (("fura", 4), ("flatbed", 3), ("isuzu", 2), ("container", 1)),
                 ("Ehtiyot qismlar", "Avtomobil", "Shina"), ("Эҳтиёт қисмлар", "Автомобил", "Шина"),
                 ("Запчасти", "Автомобиль", "Шины"), (3.0, 7.0)),
    CargoProfile("machinery", 3, (("flatbed", 6), ("fura", 4)),
                 ("Uskuna", "Stanok", "Traktor"), ("Ускуна", "Станок", "Трактор"),
                 ("Оборудование", "Станок", "Трактор"), (2.0, 5.0)),
    CargoProfile("packaging", 3, (("fura", 6), ("isuzu", 2), ("gazel", 2)),
                 ("Qadoq", "Karton", "Qog'oz"), ("Қадоқ", "Картон", "Қоғоз"),
                 ("Упаковка", "Картон", "Бумага"), (4.0, 8.0)),
    # Cargo the message did not name: stored as "other", written as a generic word.
    CargoProfile("other", 2, (("fura", 4), ("isuzu", 2.5), ("gazel", 2), ("flatbed", 1.5)),
                 ("Yuk",), ("Юк",), ("Груз",), (1.0, 4.0)),
)  # fmt: skip


@dataclass(frozen=True)
class TruckProfile:
    code: str  # a value of TruckType
    weight_range: tuple[float, float, float]  # low, high, mode (tonnes)
    uz_latn: tuple[str, ...]
    uz_cyrl: tuple[str, ...]
    ru: tuple[str, ...]
    uzs_per_km: int
    usd_per_km: float

    def words(self, style: str) -> tuple[str, ...]:
        return {"uz_latn": self.uz_latn, "uz_cyrl": self.uz_cyrl, "ru": self.ru}[style]


TRUCKS: Final = {
    t.code: t
    for t in (
        TruckProfile("fura", (16, 24, 21), ("fura", "tentli fura", "tent"),
                     ("фура", "тентли фура"), ("фура", "тент", "еврофура"), 11_000, 1.05),
        TruckProfile("refrigerator", (8, 22, 19), ("ref", "refrijerator", "muzlatgichli fura"),
                     ("реф", "рефрижератор"), ("реф", "рефрижератор", "рефка"), 14_000, 1.35),
        TruckProfile("isuzu", (3, 8, 5), ("isuzu",), ("исузу",), ("исузу",), 6_500, 0.70),
        TruckProfile("gazel", (0.5, 2, 1.5), ("gazel",), ("газель",), ("газель",), 4_000, 0.50),
        TruckProfile("flatbed", (8, 24, 20), ("ploshadka", "bortli mashina"),
                     ("площадка", "бортли машина"), ("площадка", "бортовой"), 10_500, 1.00),
        TruckProfile("tanker", (10, 28, 22), ("sisterna",), ("цистерна",),
                     ("цистерна", "бензовоз"), 13_000, 1.25),
        TruckProfile("container", (14, 28, 22), ("konteyner",), ("контейнер",),
                     ("контейнер", "контейнеровоз"), 11_500, 1.10),
        TruckProfile("dump", (10, 30, 20), ("samosval",), ("самосвал",), ("самосвал",),
                     10_000, 0.95),
        TruckProfile("van", (1, 5, 2.5), ("furgon",), ("фургон",), ("фургон",), 5_000, 0.55),
    )
}  # fmt: skip

# Prices are rounded the way people quote them.
UZS_STEP: Final = 50_000
USD_STEP: Final = 50
MIN_BILLED_KM: Final = 80
