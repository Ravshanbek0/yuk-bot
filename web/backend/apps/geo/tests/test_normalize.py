import pytest

from apps.geo.normalize import normalize_name


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Toshkent", "toshkent"),
        ("  Samarqand-shahar  ", "samarqand shahar"),
        ("Qo'qon,  Farg'ona", "qoqon fargona"),
        ("Йўл", "иул"),
        ("Ёлка", "елка"),
        ("", ""),
        ("   ,,, ", ""),
    ],
)
def test_normalize_known_cases(text: str, expected: str) -> None:
    assert normalize_name(text) == expected


def test_every_apostrophe_and_case_spelling_is_one_key() -> None:
    spellings = ["Farg'ona", "Farg‘ona", "Fargʻona", "FARG’ONA", "Fargʼona", "fargona"]

    assert {normalize_name(text) for text in spellings} == {"fargona"}


def test_cyrillic_letters_that_differ_only_by_marks_are_one_key() -> None:
    assert normalize_name("Ўзбекистон") == normalize_name("Узбекистон")
    assert normalize_name("Ёр") == normalize_name("Ер")
