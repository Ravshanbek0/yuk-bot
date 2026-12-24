"""Load the place list from apps/geo/data/locations.json into the database.

The file is the source of truth and the function is idempotent: run it again and
nothing changes; edit the file and the database follows, including removed aliases.
It uses a handful of bulk queries, so tests can seed a fresh database on every run.
"""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from django.db import transaction

from apps.geo.models import Location, LocationAlias, Region
from apps.geo.normalize import normalize_name

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "locations.json"


@dataclass(frozen=True)
class SeedReport:
    regions: int
    locations: int
    aliases: int


def load_document() -> dict[str, Any]:
    """The parsed seed file. Also used by the demo generator, which needs no database."""
    with DATA_FILE.open(encoding="utf-8") as handle:
        document: dict[str, Any] = json.load(handle)
    return document


@transaction.atomic
def seed_locations() -> SeedReport:
    document = load_document()

    regions = _sync_regions(document["regions"])
    locations = _sync_locations(document["locations"], regions)
    aliases = _sync_aliases(document["locations"], locations)

    return SeedReport(regions=len(regions), locations=len(locations), aliases=aliases)


def _sync_regions(rows: list[dict[str, str]]) -> dict[str, Region]:
    existing = {region.slug: region for region in Region.objects.all()}
    to_create, to_update = [], []
    for row in rows:
        region = existing.get(row["slug"])
        if region is None:
            to_create.append(Region(**row))
        elif any(getattr(region, key) != value for key, value in row.items()):
            for key, value in row.items():
                setattr(region, key, value)
            to_update.append(region)
    Region.objects.bulk_create(to_create)
    Region.objects.bulk_update(to_update, ["name_uz", "name_ru", "name_en"])
    return {region.slug: region for region in Region.objects.all()}


def _location_values(row: dict[str, Any], regions: dict[str, Region]) -> dict[str, Any]:
    return {
        "kind": row["kind"],
        "region": regions[row["region"]] if row["region"] else None,
        "country_code": row["country"],
        "name_uz": row["name_uz"],
        "name_ru": row["name_ru"],
        "name_en": row["name_en"],
        "latitude": row["latitude"],
        "longitude": row["longitude"],
        "geonames_id": row["geonames_id"],
    }


def _sync_locations(rows: list[dict[str, Any]], regions: dict[str, Region]) -> dict[str, Location]:
    existing = {location.slug: location for location in Location.objects.all()}
    to_create, to_update = [], []
    for row in rows:
        values = _location_values(row, regions)
        location = existing.get(row["slug"])
        if location is None:
            to_create.append(Location(slug=row["slug"], **values))
        elif any(getattr(location, key) != value for key, value in values.items()):
            for key, value in values.items():
                setattr(location, key, value)
            to_update.append(location)
    Location.objects.bulk_create(to_create)
    Location.objects.bulk_update(to_update, list(_location_values(rows[0], regions)))
    return {location.slug: location for location in Location.objects.all()}


def _sync_aliases(rows: list[dict[str, Any]], locations: dict[str, Location]) -> int:
    wanted: dict[str, tuple[int, str, str]] = {}
    for row in rows:
        location_id = locations[row["slug"]].pk
        for alias in row["aliases"]:
            key = normalize_name(alias["text"])
            if key in wanted:
                raise ValueError(f"alias {alias['text']!r} appears twice in the seed file")
            wanted[key] = (location_id, alias["text"], alias["kind"])

    existing = {alias.normalized: alias for alias in LocationAlias.objects.all()}
    to_delete = [alias.pk for key, alias in existing.items() if key not in wanted]
    to_create, to_update = [], []
    for key, (location_id, text, kind) in wanted.items():
        alias = existing.get(key)
        if alias is None:
            to_create.append(
                LocationAlias(location_id=location_id, text=text, normalized=key, kind=kind)
            )
        elif (alias.location_id, alias.text, alias.kind) != (location_id, text, kind):
            alias.location_id, alias.text, alias.kind = location_id, text, kind
            to_update.append(alias)

    LocationAlias.objects.filter(pk__in=to_delete).delete()
    LocationAlias.objects.bulk_create(to_create)
    LocationAlias.objects.bulk_update(to_update, ["location", "text", "kind"])
    return len(wanted)
