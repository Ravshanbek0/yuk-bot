import re

import pytest

from apps.loads.vocab import CargoType, TruckType
from apps.tgbot import texts


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        ("uz", "uz"),
        ("ru", "ru"),
        ("en", "en"),
        ("en-US", "en"),
        ("RU", "ru"),
        ("de", "uz"),  # not one of ours: the site's default
        ("", "uz"),
        (None, "uz"),
        (123, "uz"),
    ],
)
def test_a_telegram_language_becomes_one_of_the_sites_three(code: object, expected: str) -> None:
    assert texts.pick_language(code) == expected


@pytest.mark.parametrize("language", texts.LANGUAGES)
def test_every_cargo_and_truck_type_has_a_label_in_every_language(language: str) -> None:
    # A type added to the vocabulary without a label would show up as its raw code.
    assert set(texts.CARGO[language]) == {value for value, _ in CargoType.choices}
    assert set(texts.TRUCK[language]) == {value for value, _ in TruckType.choices}


def test_every_language_says_the_same_things() -> None:
    keys = {language: set(texts.MESSAGES[language]) for language in texts.LANGUAGES}

    assert keys["ru"] == keys["uz"] == keys["en"]


@pytest.mark.parametrize("language", texts.LANGUAGES)
def test_messages_carry_only_the_placeholders_the_code_fills_in(language: str) -> None:
    for key, message in texts.MESSAGES[language].items():
        placeholders = set(re.findall(r"\{(\w+)\}", message))
        assert placeholders <= {"n"}, key
