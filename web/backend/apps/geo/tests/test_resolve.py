import pytest

from apps.geo.models import Location
from apps.geo.services.resolve import LocationResolver

pytestmark = pytest.mark.usefixtures("locations")


def _slug(text: str) -> str | None:
    location_id = LocationResolver.from_database().resolve(text)
    return None if location_id is None else Location.objects.get(pk=location_id).slug


@pytest.mark.parametrize(
    ("text", "slug"),
    [
        # canonical names in each script
        ("Toshkent", "tashkent"),
        ("Тошкент", "tashkent"),
        ("Ташкент", "tashkent"),
        ("Tashkent", "tashkent"),
        ("Moskva", "moscow"),
        ("Москва", "moscow"),
        # case and apostrophe styles
        ("FARG‘ONA", "fergana"),
        ("farg'ona", "fergana"),
        # misspellings the seed file lists on purpose
        ("Samarkant", "samarkand"),
        ("Toshkint", "tashkent"),
        # whole-region names point to the regional centre
        ("Samarqand viloyati", "samarkand"),
        ("Ферганская область", "fergana"),
        # surrounding noise
        ("  Toshkent,  ", "tashkent"),
        ("г Ташкент", "tashkent"),
    ],
)
def test_known_spellings_resolve(text: str, slug: str) -> None:
    assert _slug(text) == slug


def test_a_town_beats_the_region_named_next_to_it() -> None:
    assert _slug("Qo'qon, Farg'ona viloyati") == "kokand"


@pytest.mark.parametrize("text", ["Toshkent Samarqand", "Moskva - Toshkent", "Бухара Самарканд"])
def test_two_different_places_in_one_text_is_ambiguous_and_resolves_to_nothing(text: str) -> None:
    assert _slug(text) is None


@pytest.mark.parametrize("text", ["Atlantis", "", "   ", "12345", "[phone]"])
def test_unknown_text_resolves_to_nothing(text: str) -> None:
    assert _slug(text) is None


def test_a_word_with_an_uzbek_suffix_is_not_guessed() -> None:
    # "Toshkentdan" ("from Tashkent") is not an alias. Guessing suffixes would sometimes
    # pick the wrong town, and a wrong place on the map is worse than a rejected load.
    assert _slug("Toshkentdan") is None


def test_the_same_place_twice_is_not_ambiguous() -> None:
    assert _slug("Toshkent Тошкент") == "tashkent"
