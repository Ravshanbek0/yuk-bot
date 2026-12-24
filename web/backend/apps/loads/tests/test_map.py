"""GET /api/v1/loads/map: active loads folded into one entry per route."""

from datetime import timedelta
from typing import Any

import pytest
from django.core.cache import cache
from django.test import Client
from django.utils import timezone

from apps.loads.tests.factories import make_load

pytestmark = pytest.mark.usefixtures("locations")

URL = "/api/v1/loads/map"


def get(**params: Any) -> Any:
    return Client().get(URL, params)


def test_loads_on_the_same_route_become_one_entry_with_a_count() -> None:
    now = timezone.now()
    make_load(1, posted_at=now - timedelta(hours=3))
    make_load(2, posted_at=now - timedelta(hours=1))
    make_load(3, origin="fergana", destination="bukhara")

    body = get().json()

    assert body["total_loads"] == 3
    routes = {(r["origin"], r["destination"]): r for r in body["routes"]}
    assert set(routes) == {("tashkent", "samarkand"), ("fergana", "bukhara")}
    assert routes[("tashkent", "samarkand")]["count"] == 2
    # the newest of the route's loads, in UTC
    assert routes[("tashkent", "samarkand")]["latest_posted_at"].endswith("Z")
    # busiest route first
    assert body["routes"][0]["count"] == 2


def test_each_place_is_listed_once_and_every_route_end_is_in_the_list() -> None:
    make_load(1, origin="tashkent", destination="samarkand")
    make_load(2, origin="tashkent", destination="bukhara")
    make_load(3, origin="samarkand", destination="tashkent")

    body = get().json()

    slugs = [place["slug"] for place in body["places"]]
    assert sorted(slugs) == ["bukhara", "samarkand", "tashkent"]
    assert len(slugs) == len(set(slugs))
    for route in body["routes"]:
        assert route["origin"] in slugs
        assert route["destination"] in slugs
    assert {"latitude", "longitude", "name_uz", "name_ru", "name_en"} <= set(body["places"][0])


def test_only_active_loads_are_drawn() -> None:
    now = timezone.now()
    make_load(1)
    make_load(2, status="expired", expires_at=now - timedelta(minutes=5))
    make_load(3, status="active", expires_at=now - timedelta(seconds=30))  # sweeper is late

    assert get().json()["total_loads"] == 1


def test_the_list_filters_apply_but_status_is_not_one_of_them() -> None:
    make_load(1, cargo_type="cement")
    make_load(2, cargo_type="metal", origin="fergana", destination="bukhara")

    assert get(cargo_type="metal").json()["total_loads"] == 1
    assert get(origin_region="fergana").json()["routes"][0]["origin"] == "fergana"
    # the map always shows what is on offer now: `status` is not accepted
    assert get(status="all").status_code == 400
    assert get(limit="5").status_code == 400  # nor are paging parameters


def test_an_empty_map_is_an_empty_map_not_an_error() -> None:
    body = get().json()

    assert body["total_loads"] == 0
    assert body["routes"] == []
    assert body["places"] == []


def test_the_map_is_computed_once_per_few_seconds() -> None:
    make_load(1)
    first = get().json()

    make_load(2)
    assert get().json()["total_loads"] == 1  # still the cached copy
    assert get().json()["generated_at"] == first["generated_at"]

    cache.clear()  # what the passing of MAP_CACHE_SECONDS does
    assert get().json()["total_loads"] == 2


def test_different_filters_are_cached_separately() -> None:
    make_load(1, cargo_type="cement")
    make_load(2, cargo_type="metal", origin="fergana", destination="bukhara")

    assert get(cargo_type="cement").json()["total_loads"] == 1
    assert get(cargo_type="metal").json()["total_loads"] == 1
    assert get().json()["total_loads"] == 2
