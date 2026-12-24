"""The places the generator draws from, read straight from the geo seed file.

Reading the JSON (not the database) keeps the generator a pure function of its
configuration: no database is needed to produce, or to test, the demo data.
"""

import math
import random
from dataclasses import dataclass, field
from functools import cache

from apps.geo.services.seed import load_document

# How often a place is a start or end of a load, relative to a typical district town (1.0
# would be "average"; towns not listed get DEFAULT_TOWN_WEIGHT). Tashkent dominates, as in
# life. These numbers shape the demo, they are not statistics about real freight.
HUB_WEIGHT = {
    "tashkent": 10, "samarkand": 5, "andijan": 4.5, "fergana": 4, "namangan": 4, "bukhara": 4,
    "kokand": 3, "nukus": 2.5, "qarshi": 2.5, "termez": 2.5, "urgench": 2.5, "navoi": 2.5,
    "olmaliq": 2.5, "asaka": 2.5, "jizzakh": 2, "chirchiq": 2, "angren": 2, "margilan": 2,
    "gulistan": 1.5, "nurafshon": 1.5, "bekobod": 1.5, "yangiyol": 1.5, "kattaqorgon": 1.2,
    "shahrisabz": 1.2, "xiva": 1.2,
    # foreign
    "almaty": 3, "moscow": 3, "shymkent": 2.5, "bishkek": 1.5, "osh": 1.5, "dushanbe": 1.5,
    "khujand": 1.5, "ashgabat": 1.0, "istanbul": 1.2, "urumqi": 1.2, "saint-petersburg": 1.0,
    "turkmenabat": 0.8, "novosibirsk": 0.8, "kazan": 0.8, "kabul": 0.8, "mazar-i-sharif": 0.8,
    "baku": 0.6, "tehran": 0.6, "mashhad": 0.5,
}  # fmt: skip
DEFAULT_TOWN_WEIGHT = 0.8
DEFAULT_FOREIGN_WEIGHT = 0.5

ROAD_FACTOR = 1.25  # road kilometres per straight-line kilometre
EARTH_RADIUS_KM = 6371.0


@dataclass(frozen=True)
class Place:
    slug: str
    is_foreign: bool
    is_centre: bool
    latitude: float
    longitude: float
    weight: float
    # Written forms by purpose; each tuple may be empty.
    uz_latn: tuple[str, ...] = field(default=())
    uz_cyrl: tuple[str, ...] = field(default=())
    ru: tuple[str, ...] = field(default=())
    other_latin: tuple[str, ...] = field(default=())  # English, variants, misspellings
    other_cyrillic: tuple[str, ...] = field(default=())
    region_latin: tuple[str, ...] = field(default=())
    region_cyrillic: tuple[str, ...] = field(default=())

    def text_for(self, style: str, rng: random.Random) -> str:
        """A way to write this place in a message of the given style.

        Mostly the canonical form, sometimes a variant or a misspelling, sometimes the
        region instead of the town (real messages are often only region-level).
        """
        roll = rng.random()
        if style == "uz_latn":
            if roll < 0.06 and self.region_latin:
                return rng.choice(self.region_latin)
            if roll < 0.20 and self.other_latin:
                return rng.choice(self.other_latin)
            return rng.choice(self.uz_latn)
        if roll < 0.06 and self.region_cyrillic:
            return rng.choice(self.region_cyrillic)
        if style == "uz_cyrl":
            if roll < 0.15 and self.ru:
                return rng.choice(self.ru)
            return rng.choice(self.uz_cyrl)
        if roll < 0.12 and self.other_cyrillic:
            return rng.choice(self.other_cyrillic)
        return rng.choice(self.ru)


def _is_cyrillic(text: str) -> bool:
    return any("\u0400" <= character <= "\u04ff" for character in text)


@cache
def load_catalogue() -> tuple[Place, ...]:
    places = []
    for row in load_document()["locations"]:
        by_kind: dict[str, list[str]] = {}
        for alias in row["aliases"]:
            by_kind.setdefault(alias["kind"], []).append(alias["text"])
        other = by_kind.get("en", []) + by_kind.get("variant", []) + by_kind.get("typo", [])
        regions = by_kind.get("region", [])
        foreign = row["kind"] == "foreign"
        default = DEFAULT_FOREIGN_WEIGHT if foreign else DEFAULT_TOWN_WEIGHT
        places.append(
            Place(
                slug=row["slug"],
                is_foreign=foreign,
                is_centre=row["kind"] == "region_centre",
                latitude=row["latitude"],
                longitude=row["longitude"],
                weight=HUB_WEIGHT.get(row["slug"], default),
                uz_latn=tuple(by_kind["uz_latn"]),
                uz_cyrl=tuple(by_kind["uz_cyrl"]),
                # Where Russian spells a place like Uzbek Cyrillic, the seed file keeps only
                # one alias (aliases are unique), so the Cyrillic form serves both.
                ru=tuple(by_kind.get("ru") or by_kind["uz_cyrl"]),
                other_latin=tuple(t for t in other if not _is_cyrillic(t)),
                other_cyrillic=tuple(t for t in other if _is_cyrillic(t)),
                region_latin=tuple(t for t in regions if not _is_cyrillic(t)),
                region_cyrillic=tuple(t for t in regions if _is_cyrillic(t)),
            )
        )
    return tuple(places)


def road_distance_km(a: Place, b: Place) -> float:
    """Straight-line (haversine) distance times a road factor. Good enough for a demo price."""
    lat1, lat2 = math.radians(a.latitude), math.radians(b.latitude)
    d_lat = lat2 - lat1
    d_lon = math.radians(b.longitude - a.longitude)
    h = math.sin(d_lat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(d_lon / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(h)) * ROAD_FACTOR
