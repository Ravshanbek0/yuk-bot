"""Place autocomplete over the alias table.

The alias table is the same one ingestion uses to read messages, so what a dispatcher can
type in the search box is exactly what the system understands. It has a few hundred rows,
so a plain query is enough; an index would not be used (see docs/DECISIONS.md).
"""

from dataclasses import dataclass

from django.db.models import Q

from apps.geo.models import AliasKind, Location, LocationAlias, LocationKind
from apps.geo.normalize import normalize_name

_EXACT, _PREFIX, _WORD_PREFIX = 0, 1, 2

# When several written forms of one place match, show the most proper one: a real name
# before a spelling variant before a misspelling.
_KIND_ORDER = {
    AliasKind.UZ_LATN: 0,
    AliasKind.EN: 1,
    AliasKind.RU: 2,
    AliasKind.UZ_CYRL: 3,
    AliasKind.REGION: 4,
    AliasKind.VARIANT: 5,
    AliasKind.TYPO: 6,
}


@dataclass(frozen=True)
class Suggestion:
    location: Location
    matched_alias: str | None


def suggest_locations(query: str, limit: int) -> list[Suggestion]:
    needle = normalize_name(query)
    if not needle:
        centres = Location.objects.filter(kind=LocationKind.REGION_CENTRE).select_related("region")
        return [Suggestion(location, None) for location in centres.order_by("slug")[:limit]]

    matches = LocationAlias.objects.filter(
        Q(normalized__startswith=needle) | Q(normalized__contains=f" {needle}")
    ).select_related("location__region")

    # One entry per place, represented by the alias that matched best.
    best: dict[int, tuple[tuple[int, int, int, str], LocationAlias]] = {}
    for alias in matches:
        if alias.normalized == needle:
            rank = _EXACT
        elif alias.normalized.startswith(needle):
            rank = _PREFIX
        else:
            rank = _WORD_PREFIX
        key = (rank, _KIND_ORDER[AliasKind(alias.kind)], len(alias.normalized), alias.normalized)
        current = best.get(alias.location_id)
        if current is None or key < current[0]:
            best[alias.location_id] = (key, alias)

    ordered = sorted(best.values(), key=lambda item: (item[0], item[1].location.slug))
    return [Suggestion(alias.location, alias.text) for _, alias in ordered[:limit]]
