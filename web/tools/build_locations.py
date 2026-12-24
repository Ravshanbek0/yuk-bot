"""Build web/backend/apps/geo/data/locations.json.

This is a one-off developer tool, not part of the running app. The JSON it writes is
committed, so nobody needs to run it unless the place list changes.

Coordinates and GeoNames ids come from GeoNames (https://www.geonames.org, licence
CC BY 4.0), read through the `geonamescache` package (its "cities15000" extract).
Names and aliases are typed in below by hand. The Russian name of every place is
checked against GeoNames' alternate names as a sanity test; mismatches are printed.

Usage (from the repository root, any venv that has geonamescache installed):

    pip install geonamescache==3.0.2
    python web/tools/build_locations.py
"""

import json
import sys
from collections import defaultdict
from pathlib import Path

import geonamescache

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from apps.geo.normalize import normalize_name  # noqa: E402

OUTPUT = ROOT / "backend" / "apps" / "geo" / "data" / "locations.json"
GEONAMESCACHE_VERSION = "3.0.2"

# slug: (uz latin, uz cyrillic, ru adjective, en, centre slug)
# The region name forms ("Farg'ona viloyati", "Ферганская область", ...) are generated
# from these and attached to the regional centre, because real messages often name
# only the region.
REGIONS = {
    "tashkent-city": ("Toshkent shahri", "Тошкент шаҳри", "город Ташкент", "Tashkent City", "tashkent"),
    "tashkent-region": ("Toshkent", "Тошкент", "Ташкентская", "Tashkent", "nurafshon"),
    "andijan": ("Andijon", "Андижон", "Андижанская", "Andijan", "andijan"),
    "bukhara": ("Buxoro", "Бухоро", "Бухарская", "Bukhara", "bukhara"),
    "fergana": ("Farg'ona", "Фарғона", "Ферганская", "Fergana", "fergana"),
    "jizzakh": ("Jizzax", "Жиззах", "Джизакская", "Jizzakh", "jizzakh"),
    "karakalpakstan": ("Qoraqalpog'iston", "Қорақалпоғистон", "Каракалпакстан", "Karakalpakstan", "nukus"),
    "kashkadarya": ("Qashqadaryo", "Қашқадарё", "Кашкадарьинская", "Kashkadarya", "qarshi"),
    "khorezm": ("Xorazm", "Хоразм", "Хорезмская", "Khorezm", "urgench"),
    "namangan": ("Namangan", "Наманган", "Наманганская", "Namangan", "namangan"),
    "navoi": ("Navoiy", "Навоий", "Навоийская", "Navoi", "navoi"),
    "samarkand": ("Samarqand", "Самарқанд", "Самаркандская", "Samarkand", "samarkand"),
    "surkhandarya": ("Surxondaryo", "Сурхондарё", "Сурхандарьинская", "Surkhandarya", "termez"),
    "syrdarya": ("Sirdaryo", "Сирдарё", "Сырдарьинская", "Syrdarya", "gulistan"),
}

REGION_NAMES = {
    "tashkent-city": ("Toshkent shahri", "город Ташкент", "Tashkent City"),
    "tashkent-region": ("Toshkent viloyati", "Ташкентская область", "Tashkent Region"),
    "andijan": ("Andijon viloyati", "Андижанская область", "Andijan Region"),
    "bukhara": ("Buxoro viloyati", "Бухарская область", "Bukhara Region"),
    "fergana": ("Farg'ona viloyati", "Ферганская область", "Fergana Region"),
    "jizzakh": ("Jizzax viloyati", "Джизакская область", "Jizzakh Region"),
    "karakalpakstan": ("Qoraqalpog'iston Respublikasi", "Республика Каракалпакстан", "Republic of Karakalpakstan"),
    "kashkadarya": ("Qashqadaryo viloyati", "Кашкадарьинская область", "Kashkadarya Region"),
    "khorezm": ("Xorazm viloyati", "Хорезмская область", "Khorezm Region"),
    "namangan": ("Namangan viloyati", "Наманганская область", "Namangan Region"),
    "navoi": ("Navoiy viloyati", "Навоийская область", "Navoi Region"),
    "samarkand": ("Samarqand viloyati", "Самаркандская область", "Samarkand Region"),
    "surkhandarya": ("Surxondaryo viloyati", "Сурхандарьинская область", "Surkhandarya Region"),
    "syrdarya": ("Sirdaryo viloyati", "Сырдарьинская область", "Syrdarya Region"),
}

# Hand-written region-level aliases that the generated forms do not cover.
REGION_EXTRA = {
    "tashkent-city": ["Toshkent sh", "г Ташкент", "Ташкент г", "Tashkent city", "Тошкент ш"],
    "karakalpakstan": ["QQR", "ҚҚР", "Qoraqalpogiston", "Каракалпакия", "Qoraqalpoq"],
}


def place(slug, gid, kind, region, country, uz, cyr, ru, en, extras=(), typos=()):
    return {
        "slug": slug,
        "gid": gid,
        "kind": kind,
        "region": region,
        "country": country,
        "uz": uz,
        "cyr": cyr,
        "ru": ru,
        "en": en,
        "extras": list(extras),
        "typos": list(typos),
    }


def uz(slug, gid, kind, region, *rest, **kw):
    return place(slug, gid, kind, region, "UZ", *rest, **kw)


def foreign(slug, gid, country, *rest, **kw):
    return place(slug, gid, "foreign", None, country, *rest, **kw)


C, T = "region_centre", "district_town"

PLACES = [
    # Regional centres
    uz("tashkent", 1512569, C, "tashkent-city", "Toshkent", "Тошкент", "Ташкент", "Tashkent",
       ["Toshkent shahri", "Тошкент шаҳри"], ["Toshkint", "Toshkant", "Tashkend", "Tashkant", "Тошкинт"]),
    uz("nurafshon", 1512524, C, "tashkent-region", "Nurafshon", "Нурафшон", "Нурафшан", "Nurafshon",
       ["Tuytepa", "Тўйтепа", "Туйтепа"], ["Nurafshan", "Nurafshun"]),
    uz("andijan", 1514588, C, "andijan", "Andijon", "Андижон", "Андижан", "Andijan",
       [], ["Andizhan", "Andijn"]),
    uz("bukhara", 1217662, C, "bukhara", "Buxoro", "Бухоро", "Бухара", "Bukhara",
       ["Bukhoro"], ["Buxara", "Buhoro", "Buxaro"]),
    uz("fergana", 1514019, C, "fergana", "Farg'ona", "Фарғона", "Фергана", "Fergana",
       ["Ferghana", "Farghona"], ["Fargana"]),
    uz("jizzakh", 1513886, C, "jizzakh", "Jizzax", "Жиззах", "Джизак", "Jizzakh",
       ["Jizzak", "Dzhizak", "Джиззах"], ["Jizax", "Jizzaq"]),
    uz("nukus", 601294, C, "karakalpakstan", "Nukus", "Нукус", "Нукус", "Nukus",
       ["Nokis", "Нокис"], ["Nokus", "Nukis"]),
    uz("qarshi", 1216311, C, "kashkadarya", "Qarshi", "Қарши", "Карши", "Karshi",
       ["Qarshi shahri"], ["Karshy", "Qarshy", "Qarsi"]),
    uz("urgench", 1512473, C, "khorezm", "Urganch", "Урганч", "Ургенч", "Urgench",
       ["Urgench"], ["Urgunch", "Urganj", "Urgenc"]),
    uz("namangan", 1513157, C, "namangan", "Namangan", "Наманган", "Наманган", "Namangan",
       [], ["Namagan", "Namangon"]),
    uz("navoi", 1513131, C, "navoi", "Navoiy", "Навоий", "Навои", "Navoi",
       ["Навойи"], ["Navoy", "Navoyi", "Navaiy"]),
    uz("samarkand", 1216265, C, "samarkand", "Samarqand", "Самарқанд", "Самарканд", "Samarkand",
       [], ["Samarkant", "Samarqant", "Samarkan", "Самарқант"]),
    uz("termez", 1215957, C, "surkhandarya", "Termiz", "Термиз", "Термез", "Termez",
       [], ["Termes", "Termis"]),
    uz("gulistan", 1513966, C, "syrdarya", "Guliston", "Гулистон", "Гулистан", "Gulistan",
       [], ["Gulistn", "Guliston shahri"]),
    # Fergana region
    uz("kokand", 1512979, T, "fergana", "Qo'qon", "Қўқон", "Коканд", "Kokand",
       ["Kokan"], ["Qokon", "Qukon", "Kuqon"]),
    uz("margilan", 1513243, T, "fergana", "Marg'ilon", "Марғилон", "Маргилан", "Margilan",
       ["Margelan"], ["Margilon", "Margilan"]),
    uz("quvasoy", 1513331, T, "fergana", "Quvasoy", "Қувасой", "Кувасай", "Kuvasay",
       ["Kuvasoy"], ["Quvasay"]),
    uz("beshariq", 1514382, T, "fergana", "Beshariq", "Бешариқ", "Бешарык", "Besharyk",
       ["Besharik"], ["Beshariq"]),
    uz("rishton", 1512955, T, "fergana", "Rishton", "Риштон", "Риштан", "Rishtan",
       [], ["Rishtn"]),
    uz("quva", 1526979, T, "fergana", "Quva", "Қува", "Кува", "Kuva",
       [], ["Quwa"]),
    # Andijan region
    uz("asaka", 1513271, T, "andijan", "Asaka", "Асака", "Асака", "Asaka", [], ["Assaka"]),
    uz("shahrixon", 1512832, T, "andijan", "Shahrixon", "Шаҳрихон", "Шахрихан", "Shakhrikhan",
       ["Shahrikhan", "Shahrihon"], ["Shaxrixon"]),
    uz("xonobod", 1513578, T, "andijan", "Xonobod", "Хонобод", "Ханабад", "Khanabad",
       ["Khonobod"], ["Hanobod"]),
    # Namangan region
    uz("chust", 1514192, T, "namangan", "Chust", "Чуст", "Чуст", "Chust", [], ["Chus"]),
    uz("pop", 1513023, T, "namangan", "Pop", "Поп", "Пап", "Pap", ["Pap"], []),
    uz("kosonsoy", 1513714, T, "namangan", "Kosonsoy", "Косонсой", "Касансай", "Kasansay",
       ["Kasansoy"], ["Kosonsay"]),
    uz("chortoq", 1514258, T, "namangan", "Chortoq", "Чортоқ", "Чартак", "Chartak",
       ["Chartoq"], ["Chortok"]),
    uz("uychi", 1512449, T, "namangan", "Uychi", "Уйчи", "Уйчи", "Uychi", [], []),
    uz("uchqorgon", 1512501, T, "namangan", "Uchqo'rg'on", "Учқўрғон", "Учкурган", "Uchkurgan",
       [], ["Uchqorgon", "Uchkorgon"]),
    uz("toraqorgon", 1512549, T, "namangan", "To'raqo'rg'on", "Тўрақўрғон", "Туракурган", "Turakurgan",
       [], ["Toraqorgon"]),
    # Tashkent region
    uz("chirchiq", 1514210, T, "tashkent-region", "Chirchiq", "Чирчиқ", "Чирчик", "Chirchik",
       ["Chirchik"], ["Chirchk"]),
    uz("angren", 1514581, T, "tashkent-region", "Angren", "Ангрен", "Ангрен", "Angren", [], ["Angern"]),
    uz("olmaliq", 1513064, T, "tashkent-region", "Olmaliq", "Олмалиқ", "Алмалык", "Almalyk",
       ["Almalik"], ["Olmalik"]),
    uz("bekobod", 1514402, T, "tashkent-region", "Bekobod", "Бекобод", "Бекабад", "Bekabad",
       [], ["Bekobot"]),
    uz("yangiyol", 1512339, T, "tashkent-region", "Yangiyo'l", "Янгийўл", "Янгиюль", "Yangiyul",
       [], ["Yangiyol"]),
    uz("ohangaron", 1513072, T, "tashkent-region", "Ohangaron", "Оҳангарон", "Ахангаран", "Akhangaran",
       ["Ahangaran"], ["Ohangaran"]),
    uz("piskent", 1512986, T, "tashkent-region", "Piskent", "Пискент", "Пскент", "Pskent",
       [], ["Pskent"]),
    uz("parkent", 1513017, T, "tashkent-region", "Parkent", "Паркент", "Паркент", "Parkent", [], ["Parkint"]),
    uz("gazalkent", 1513996, T, "tashkent-region", "G'azalkent", "Ғазалкент", "Газалкент", "Gazalkent",
       [], ["Gazalkend"]),
    uz("chinoz", 1514215, T, "tashkent-region", "Chinoz", "Чиноз", "Чиназ", "Chinaz", [], ["Chinas"]),
    # Samarkand region
    uz("kattaqorgon", 1216982, T, "samarkand", "Kattaqo'rg'on", "Каттақўрғон", "Каттакурган", "Kattakurgan",
       [], ["Kattaqorgon", "Kattakorgon"]),
    uz("urgut", 1215839, T, "samarkand", "Urgut", "Ургут", "Ургут", "Urgut", [], ["Urgyt"]),
    uz("bulungur", 1217658, T, "samarkand", "Bulung'ur", "Булунғур", "Булунгур", "Bulungur",
       [], ["Bulungir"]),
    # Bukhara region
    uz("kogon", 1217180, T, "bukhara", "Kogon", "Когон", "Каган", "Kagan", ["Kagan"], ["Kogan"]),
    uz("gijduvon", 1513983, T, "bukhara", "G'ijduvon", "Ғиждувон", "Гиждуван", "Gijduvan",
       [], ["Gijduwon"]),
    uz("qorakol", 1217084, T, "bukhara", "Qorako'l", "Қоракўл", "Каракуль", "Karakul",
       [], ["Qorakul"]),
    uz("vobkent", 1512423, T, "bukhara", "Vobkent", "Вобкент", "Вабкент", "Vabkent",
       [], ["Vobkend"]),
    # Kashkadarya region
    uz("shahrisabz", 1216187, T, "kashkadarya", "Shahrisabz", "Шаҳрисабз", "Шахрисабз", "Shakhrisabz",
       ["Shahrisabz"], ["Shaxrisabz", "Shahrisabs"]),
    uz("koson", 1217007, T, "kashkadarya", "Koson", "Косон", "Касан", "Kasan", [], ["Kason"]),
    uz("kitob", 1216787, T, "kashkadarya", "Kitob", "Китоб", "Китаб", "Kitab", [], []),
    uz("muborak", 1216475, T, "kashkadarya", "Muborak", "Муборак", "Мубарек", "Mubarek",
       ["Mubarak"], ["Muborek"]),
    uz("guzor", 1217262, T, "kashkadarya", "G'uzor", "Ғузор", "Гузар", "Guzar", [], ["Guzor"]),
    # Surkhandarya region
    uz("denov", 1217474, T, "surkhandarya", "Denov", "Денов", "Денау", "Denau", [], ["Denou"]),
    uz("boysun", 1217734, T, "surkhandarya", "Boysun", "Бойсун", "Байсун", "Baysun", [], ["Boysin"]),
    uz("shorchi", 1216115, T, "surkhandarya", "Sho'rchi", "Шўрчи", "Шурчи", "Shurchi", [], ["Shorchi"]),
    # Jizzakh region
    uz("zomin", 1215694, T, "jizzakh", "Zomin", "Зомин", "Заамин", "Zaamin", [], ["Zamin"]),
    uz("gallaorol", 1514008, T, "jizzakh", "G'allaorol", "Ғаллаорол", "Галляарал", "Gallyaaral",
       ["Gallaorol"], ["Galaorol"]),
    uz("paxtakor", 1513038, T, "jizzakh", "Paxtakor", "Пахтакор", "Пахтакор", "Pakhtakor",
       [], ["Pahtakor"]),
    uz("dostlik", 1514125, T, "jizzakh", "Do'stlik", "Дўстлик", "Дустлик", "Dustlik", [], ["Dostlik"]),
    # Syrdarya region
    uz("yangiyer", 1512342, T, "syrdarya", "Yangiyer", "Янгиер", "Янгиер", "Yangiyer", [], ["Yangier"]),
    uz("sirdaryo", 1512770, T, "syrdarya", "Sirdaryo", "Сирдарё", "Сырдарья", "Syrdarya",
       [], ["Sirdarya"]),
    # Navoi region
    uz("nurota", 1513087, T, "navoi", "Nurota", "Нурота", "Нурата", "Nurata", [], []),
    uz("uchquduq", 1512506, T, "navoi", "Uchquduq", "Учқудуқ", "Учкудук", "Uchkuduk",
       [], ["Uchqudiq"]),
    # Khorezm region
    uz("xiva", 1513604, T, "khorezm", "Xiva", "Хива", "Хива", "Khiva", ["Hiva"], ["Xiwa"]),
    uz("shovot", 1512790, T, "khorezm", "Shovot", "Шовот", "Шават", "Shavat", [], []),
    uz("gurlan", 1513962, T, "khorezm", "Gurlan", "Гурлан", "Гурлен", "Gurlen", [], []),
    uz("hazorasp", 1513957, T, "khorezm", "Hazorasp", "Ҳазорасп", "Хазарасп", "Khazarasp",
       ["Xazorasp"], ["Hazarasp"]),
    # Karakalpakstan
    uz("xojayli", 601339, T, "karakalpakstan", "Xo'jayli", "Хўжайли", "Ходжейли", "Khodzheyli",
       ["Khojeli"], ["Xojayli", "Hojayli"]),
    uz("qongirot", 601323, T, "karakalpakstan", "Qo'ng'irot", "Қўнғирот", "Кунград", "Kungrad",
       [], ["Qongirot", "Kungirat"]),
    uz("beruniy", 1514387, T, "karakalpakstan", "Beruniy", "Беруний", "Беруни", "Beruniy",
       ["Biruni"], ["Beruni"]),
    uz("tortkol", 1513092, T, "karakalpakstan", "To'rtko'l", "Тўртқўл", "Турткуль", "Turtkul",
       [], ["Tortkol"]),
    uz("mangit", 1513245, T, "karakalpakstan", "Mang'it", "Манғит", "Мангит", "Mangit", [], ["Mangyt"]),
    # Foreign destinations that appear often in Uzbek freight
    foreign("almaty", 1526384, "KZ", "Almati", "Алмати", "Алматы", "Almaty",
            ["Alma-Ata", "Алма-Ата", "Olmaota"], ["Almata"]),
    foreign("shymkent", 1518980, "KZ", "Chimkent", "Чимкент", "Шымкент", "Shymkent",
            ["Shimkent", "Шимкент"], ["Chimkend"]),
    foreign("astana", 1526273, "KZ", "Ostona", "Остона", "Астана", "Astana",
            ["Nur-Sultan", "Нур-Султан"], ["Astna"]),
    foreign("aktau", 610612, "KZ", "Oqtov", "Оқтов", "Актау", "Aktau", [], ["Aktay"]),
    foreign("taraz", 1516905, "KZ", "Taroz", "Тароз", "Тараз", "Taraz", [], []),
    foreign("bishkek", 1528675, "KG", "Bishkek", "Бишкек", "Бишкек", "Bishkek",
            ["Pishpek", "Пишпек"], ["Bishkec"]),
    foreign("osh", 1527534, "KG", "O'sh", "Ўш", "Ош", "Osh", [], []),
    foreign("dushanbe", 1221874, "TJ", "Dushanbe", "Душанбе", "Душанбе", "Dushanbe",
            ["Dyushanbe"], ["Dushambe"]),
    foreign("khujand", 1514879, "TJ", "Xo'jand", "Хўжанд", "Худжанд", "Khujand",
            ["Khodjent", "Ходжент", "Xujand"], ["Hojand"]),
    foreign("ashgabat", 162183, "TM", "Ashxobod", "Ашхобод", "Ашхабад", "Ashgabat",
            ["Ashkhabad", "Ashgabad", "Ashhabad"], ["Ashgabad"]),
    foreign("turkmenabat", 1219649, "TM", "Turkmenobod", "Туркменобод", "Туркменабат", "Turkmenabat",
            ["Chardzhou", "Чарджоу", "Chorjo'y", "Chardjou"], ["Turkmenabad"]),
    foreign("dashoguz", 601734, "TM", "Dashovuz", "Дашовуз", "Дашогуз", "Dashoguz",
            ["Tashauz", "Ташауз"], ["Dashoguz"]),
    foreign("moscow", 524901, "RU", "Moskva", "Москва", "Москва", "Moscow",
            ["Moskow"], ["Maskva", "Moskwa"]),
    foreign("saint-petersburg", 498817, "RU", "Sankt-Peterburg", "Санкт-Петербург", "Санкт-Петербург",
            "Saint Petersburg", ["Peterburg", "Питер", "СПб", "SPb", "Petersburg"], ["Sankt Peterburg"]),
    foreign("novosibirsk", 1496747, "RU", "Novosibirsk", "Новосибирск", "Новосибирск", "Novosibirsk",
            [], ["Novosibrsk"]),
    foreign("yekaterinburg", 1486209, "RU", "Yekaterinburg", "Екатеринбург", "Екатеринбург",
            "Yekaterinburg", ["Ekaterinburg"], ["Ekaterinbug"]),
    foreign("kazan", 551487, "RU", "Qozon", "Қозон", "Казань", "Kazan", [], []),
    foreign("krasnodar", 542420, "RU", "Krasnodar", "Краснодар", "Краснодар", "Krasnodar", [], []),
    foreign("mazar-i-sharif", 1133616, "AF", "Mozori Sharif", "Мозори Шариф", "Мазари-Шариф",
            "Mazar-i-Sharif", ["Mazar", "Mazar-e-Sharif", "Mazari Sharif"], []),
    foreign("kabul", 1138958, "AF", "Kobul", "Кобул", "Кабул", "Kabul", [], ["Kabol"]),
    foreign("tehran", 112931, "IR", "Tehron", "Теҳрон", "Тегеран", "Tehran", ["Teheran"], []),
    foreign("mashhad", 124665, "IR", "Mashhad", "Машҳад", "Мешхед", "Mashhad", ["Meshed"], []),
    foreign("istanbul", 745044, "TR", "Istanbul", "Истанбул", "Стамбул", "Istanbul",
            ["Stambul", "Stanbul"], ["Istambul"]),
    foreign("ankara", 323786, "TR", "Anqara", "Анқара", "Анкара", "Ankara", [], []),
    foreign("urumqi", 1529102, "CN", "Urumchi", "Урумчи", "Урумчи", "Urumqi",
            ["Urumchi", "Ürümqi"], ["Urumki"]),
    foreign("kashgar", 1280849, "CN", "Qashqar", "Қашқар", "Кашгар", "Kashgar", [], ["Kashkar"]),
    foreign("baku", 587084, "AZ", "Boku", "Боку", "Баку", "Baku", [], []),
]


def region_aliases(slug):
    uz_stem, cyr_stem, ru_adj, en_stem, _ = REGIONS[slug]
    out = list(REGION_EXTRA.get(slug, []))
    if slug == "tashkent-city":
        return out
    out += [
        f"{uz_stem} viloyati", f"{uz_stem} vil", f"{uz_stem} viloyat",
        f"{cyr_stem} вилояти", f"{cyr_stem} вил",
        f"{ru_adj} область", f"{ru_adj} обл",
        f"{en_stem} region", f"{en_stem} province", f"{en_stem} oblast",
    ]
    if slug == "karakalpakstan":
        out += ["Qoraqalpog'iston Respublikasi", "Республика Каракалпакстан"]
    return out


def main():
    cache = geonamescache.GeonamesCache().get_cities()
    by_id = {int(c["geonameid"]): c for c in cache.values()}

    locations = []
    seen = {}  # normalized alias -> slug
    problems = []
    region_centres = {r[4]: slug for slug, r in REGIONS.items()}

    for p in PLACES:
        gn = by_id.get(p["gid"])
        if gn is None:
            problems.append(f"{p['slug']}: GeoNames id {p['gid']} not found")
            continue
        aliases = [
            (p["uz"], "uz_latn"),
            (p["cyr"], "uz_cyrl"),
            (p["ru"], "ru"),
            (p["en"], "en"),
        ]
        aliases += [(a, "variant") for a in p["extras"]]
        aliases += [(a, "typo") for a in p["typos"]]
        if p["slug"] in region_centres:
            aliases += [(a, "region") for a in region_aliases(region_centres[p["slug"]])]

        unique = []
        local = set()
        for text, kind in aliases:
            key = normalize_name(text)
            if not key or key in local:
                continue
            local.add(key)
            if key in seen and seen[key] != p["slug"]:
                problems.append(f"alias {text!r} ({key!r}) is used by {seen[key]} and {p['slug']}")
                continue
            seen[key] = p["slug"]
            unique.append({"text": text, "kind": kind})

        alt = {normalize_name(a) for a in gn["alternatenames"]}
        if normalize_name(p["ru"]) not in alt:
            print(f"note: Russian name {p['ru']!r} of {p['slug']} is not among GeoNames alternate names")

        locations.append(
            {
                "slug": p["slug"],
                "geonames_id": p["gid"],
                "kind": p["kind"],
                "region": p["region"],
                "country": p["country"],
                "latitude": round(gn["latitude"], 4),
                "longitude": round(gn["longitude"], 4),
                "name_uz": p["uz"],
                "name_ru": p["ru"],
                "name_en": p["en"],
                "aliases": unique,
            }
        )

    if problems:
        print("\n".join(problems))
        sys.exit(1)

    document = {
        "meta": {
            "coordinates": "GeoNames, https://www.geonames.org (cities15000 extract)",
            "licence": "CC BY 4.0, https://creativecommons.org/licenses/by/4.0/",
            "read_with": f"geonamescache {GEONAMESCACHE_VERSION}",
            "names": "Typed by hand in web/tools/build_locations.py",
        },
        "regions": [
            {
                "slug": slug,
                "name_uz": REGION_NAMES[slug][0],
                "name_ru": REGION_NAMES[slug][1],
                "name_en": REGION_NAMES[slug][2],
            }
            for slug in REGIONS
        ],
        "locations": locations,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(document, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    by_kind = defaultdict(int)
    for loc in locations:
        by_kind[loc["kind"]] += 1
    total_aliases = sum(len(loc["aliases"]) for loc in locations)
    print(f"wrote {OUTPUT.relative_to(ROOT.parent)}: {len(locations)} locations {dict(by_kind)}, "
          f"{total_aliases} aliases")


if __name__ == "__main__":
    main()
