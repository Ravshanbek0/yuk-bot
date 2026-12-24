"""GET /api/v1/locations?q=: autocomplete over place names and aliases."""

from typing import Any

import pytest
from django.test import Client

pytestmark = pytest.mark.usefixtures("locations")

URL = "/api/v1/locations"


def get(**params: Any) -> Any:
    return Client().get(URL, params)


def slugs(response: Any) -> list[str]:
    return [row["slug"] for row in response.json()]


def test_a_prefix_finds_the_place_and_says_which_name_matched() -> None:
    response = get(q="tosh")

    assert response.status_code == 200
    first = response.json()[0]
    assert first["slug"] == "tashkent"
    assert first["matched_alias"] == "Toshkent"
    assert {"slug", "kind", "region", "name_uz", "name_ru", "name_en", "latitude"} <= set(first)


@pytest.mark.parametrize(
    ("query", "slug"),
    [
        ("samar", "samarkand"),  # Uzbek Latin
        ("Samarqand", "samarkand"),
        ("SAMARKAND", "samarkand"),  # case does not matter
        ("самар", "samarkand"),  # Russian
        ("ташкент", "tashkent"),
        ("тошк", "tashkent"),  # Uzbek Cyrillic
        ("fargo", "fergana"),  # a name written with an apostrophe, typed without it
    ],
)
def test_places_are_found_in_every_script_and_spelling(query: str, slug: str) -> None:
    assert slugs(get(q=query))[0] == slug


def test_the_proper_name_beats_a_misspelling_that_also_matches() -> None:
    # "Samarkan" is a recorded typo that also starts with "samar": it must not be offered
    # while the real name matches.
    first = get(q="samar").json()[0]

    assert first["matched_alias"] == "Samarqand"


def test_every_place_appears_once_even_if_several_of_its_names_match() -> None:
    result = slugs(get(q="t", limit=25))

    assert len(result) == len(set(result))


def test_no_query_lists_region_centres_so_a_picker_has_something_to_show() -> None:
    body = get().json()

    assert len(body) == 10
    assert all(row["matched_alias"] is None for row in body)


def test_limit_caps_the_answer() -> None:
    assert len(get(q="a", limit=3).json()) <= 3


def test_nothing_matches_gives_an_empty_list_not_an_error() -> None:
    response = get(q="zzzzzz")

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize(
    "params",
    [{"q": "x" * 101}, {"limit": "0"}, {"limit": "26"}, {"query": "tosh"}],
)
def test_bad_parameters_are_a_400(params: dict[str, str]) -> None:
    response = get(**params)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "validation_error"


def test_sql_wildcards_are_punctuation_not_patterns() -> None:
    everything = get(limit=25).json()

    # Punctuation is turned into a separator, so these are "no query", not "match all".
    assert get(q="%", limit=25).json() == everything
    assert get(q="_", limit=25).json() == everything
    # If "_" were a one-character wildcard, "t_sh" would match "Tosh..." and "Tash...".
    assert get(q="t_sh").json() == []
    # A leading "%" does not open the pattern up: only places that start with "osh" match.
    assert slugs(get(q="%osh")) == ["osh"]
