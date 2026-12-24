import pytest

from apps.ingest.sources.demo.profiles import CARGO, STYLES, TRUCKS
from apps.loads.vocab import CargoType, TruckType, classify_cargo, classify_truck


def _cargo_words() -> list[tuple[str, str]]:
    return [
        (word, profile.code)
        for profile in CARGO
        for style in STYLES
        for word in profile.words(style)
    ]


def _truck_words() -> list[tuple[str, str]]:
    return [
        (word, truck.code)
        for truck in TRUCKS.values()
        for style in STYLES
        for word in truck.words(style)
    ]


@pytest.mark.parametrize(("word", "code"), _cargo_words())
def test_every_word_the_demo_uses_for_a_cargo_classifies_to_that_cargo(
    word: str, code: str
) -> None:
    assert classify_cargo(word) == CargoType(code)


@pytest.mark.parametrize(("word", "code"), _truck_words())
def test_every_word_the_demo_uses_for_a_truck_classifies_to_that_truck(
    word: str, code: str
) -> None:
    assert classify_truck(word) == TruckType(code)


def test_cargo_inside_a_longer_phrase() -> None:
    assert classify_cargo("Sement 20 tonna") == CargoType.CEMENT
    assert classify_cargo("Груз: Мебель, хрупкое") == CargoType.FURNITURE


@pytest.mark.parametrize("text", [None, "", "abrakadabra", "   "])
def test_unknown_cargo_is_other_and_unknown_truck_is_missing_never_guessed(
    text: str | None,
) -> None:
    assert classify_cargo(text) == CargoType.OTHER
    assert classify_truck(text) is None


def test_a_short_stem_only_matches_the_whole_word() -> None:
    # "un" (flour) must not claim every word that starts with "un".
    assert classify_cargo("Un") == CargoType.GRAIN_FLOUR
    assert classify_cargo("universal") == CargoType.OTHER
