"""Turn the text of a place into a Location, or say that it cannot be done.

The rules are deliberately conservative, because a wrong place on a map is worse than a
rejected load:

* Exact alias match first ("Farg'onadan" is not one; "Farg'ona" is).
* Otherwise scan the words left to right, always taking the longest alias that fits
  (up to three words). "Toshkent viloyati" is one alias that means the Tashkent region,
  not the word "Toshkent" followed by noise.
* Names of whole regions ("Namangan viloyati") are weaker than names of towns. If a text
  names a region and a town, the town wins ("Qo'qon, Farg'ona viloyati" is Qo'qon).
* If the text still names two different places, it is ambiguous and the answer is None.
"""

from collections.abc import Mapping

from apps.geo.models import AliasKind, LocationAlias
from apps.geo.normalize import normalize_name

_MAX_WORDS = 3


class LocationResolver:
    def __init__(self, aliases: Mapping[str, tuple[int, bool]]) -> None:
        """`aliases` maps a normalised alias to (location id, is it a whole-region name)."""
        self._aliases = dict(aliases)
        self._longest = min(_MAX_WORDS, max((len(a.split()) for a in aliases), default=1))

    @classmethod
    def from_database(cls) -> "LocationResolver":
        rows = LocationAlias.objects.values_list("normalized", "location_id", "kind")
        return cls(
            {key: (location_id, kind == AliasKind.REGION) for key, location_id, kind in rows}
        )

    def resolve(self, text: str) -> int | None:
        words = normalize_name(text).split()
        found: dict[int, bool] = {}  # location id -> matched only through a region name
        index = 0
        while index < len(words):
            for length in range(min(self._longest, len(words) - index), 0, -1):
                match = self._aliases.get(" ".join(words[index : index + length]))
                if match is not None:
                    location_id, via_region = match
                    found[location_id] = found.get(location_id, True) and via_region
                    index += length
                    break
            else:
                index += 1

        specific = [location_id for location_id, via_region in found.items() if not via_region]
        candidates = specific or list(found)
        return candidates[0] if len(candidates) == 1 else None
