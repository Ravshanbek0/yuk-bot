"""GET /api/v1/loads and GET /api/v1/loads/{public_id}."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Any
from uuid import uuid4

import pytest
from django.test import Client
from django.utils import timezone

from apps.loads.models import Load
from apps.loads.tests.factories import make_load

pytestmark = pytest.mark.usefixtures("locations")

URL = "/api/v1/loads"


def get(**params: Any) -> Any:
    return Client().get(URL, params)


def ids(response: Any) -> list[str]:
    return [row["public_id"] for row in response.json()["results"]]


def public(*loads: Load) -> list[str]:
    return [str(load.public_id) for load in loads]


# --- what is listed, and in which order ---------------------------------------------------


def test_the_default_list_is_active_loads_newest_first() -> None:
    now = timezone.now()
    oldest = make_load("oldest", posted_at=now - timedelta(hours=5))
    newest = make_load("newest", posted_at=now - timedelta(hours=1))
    middle = make_load("middle", posted_at=now - timedelta(hours=3))

    response = get()

    assert response.status_code == 200
    assert ids(response) == public(newest, middle, oldest)
    assert response.json()["next_cursor"] is None


def test_expired_loads_are_hidden_unless_asked_for() -> None:
    now = timezone.now()
    live = make_load("live")
    gone = make_load(
        "gone",
        status="expired",
        posted_at=now - timedelta(hours=9),
        expires_at=now - timedelta(hours=1),
    )
    # The sweeper runs every few seconds; until it does, a load past its time is still
    # marked active. The API must not show it as available meanwhile.
    late = make_load(
        "late",
        status="active",
        posted_at=now - timedelta(hours=8),
        expires_at=now - timedelta(minutes=1),
    )

    assert ids(get()) == public(live)
    assert ids(get(status="active")) == public(live)
    assert ids(get(status="expired")) == public(gone)
    assert sorted(ids(get(status="all"))) == sorted(public(live, gone, late))


# --- filters ------------------------------------------------------------------------------


@pytest.fixture
def fleet() -> dict[str, Load]:
    today = timezone.localdate()
    return {
        "cement": make_load(
            "cement",
            origin="tashkent",
            destination="samarkand",
            cargo_type="cement",
            truck_type="fura",
            weight_tons=Decimal("20"),
            price_amount=Decimal("3000000"),
            price_currency="UZS",
            pickup_date=today + timedelta(days=1),
        ),
        "fruit": make_load(
            "fruit",
            origin="tashkent",
            destination="bukhara",
            cargo_type="fruit_vegetables",
            truck_type="refrigerator",
            weight_tons=Decimal("8"),
            price_amount=Decimal("500"),
            price_currency="USD",
            pickup_date=today + timedelta(days=5),
        ),
        "metal": make_load(
            "metal",
            origin="fergana",
            destination="samarkand",
            cargo_type="metal",
            truck_type="flatbed",
            weight_tons=Decimal("12"),
            price_negotiable=True,
        ),
        # states neither a weight, a truck, a price nor a pickup day
        "bare": make_load(
            "bare",
            origin="namangan",
            destination="tashkent",
            cargo_type="food",
            truck_type=None,
            weight_tons=None,
        ),
    }


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({"origin": "tashkent"}, {"cement", "fruit"}),
        ({"destination": "samarkand"}, {"cement", "metal"}),
        ({"origin": "tashkent", "destination": "samarkand"}, {"cement"}),
        ({"origin_region": "tashkent-city"}, {"cement", "fruit"}),
        ({"destination_region": "samarkand"}, {"cement", "metal"}),
        ({"origin_region": "no-such-region"}, set()),
        ({"cargo_type": "metal"}, {"metal"}),
        ({"truck_type": "refrigerator"}, {"fruit"}),
        ({"weight_min": "10"}, {"cement", "metal"}),
        ({"weight_max": "10"}, {"fruit"}),
        ({"weight_min": "8", "weight_max": "12"}, {"fruit", "metal"}),
        ({"currency": "UZS"}, {"cement"}),
        ({"currency": "USD"}, {"fruit"}),
        ({"currency": "UZS", "price_min": "2000000"}, {"cement"}),
        # 500 is dollars: a limit in sums never matches it, and 3 000 000 sums is not "<= 1000"
        ({"currency": "UZS", "price_max": "1000"}, set()),
        ({"currency": "USD", "price_max": "1000"}, {"fruit"}),
    ],
)
def test_filters_narrow_the_list(
    fleet: dict[str, Load], params: dict[str, str], expected: set[str]
) -> None:
    response = get(**params)

    assert response.status_code == 200
    assert set(ids(response)) == {str(fleet[name].public_id) for name in expected}


def test_a_load_that_does_not_say_a_value_never_matches_a_filter_on_it(
    fleet: dict[str, Load],
) -> None:
    # "bare" has no weight, "metal" no price: filtering by either must not return them as
    # if they had passed.
    assert str(fleet["bare"].public_id) not in ids(get(weight_min="0"))
    assert str(fleet["metal"].public_id) not in ids(get(currency="UZS", price_min="0"))
    assert str(fleet["bare"].public_id) not in ids(get(truck_type="fura"))


def test_pickup_day_filters(fleet: dict[str, Load]) -> None:
    today = timezone.localdate()

    soon = get(pickup_to=(today + timedelta(days=2)).isoformat())
    later = get(pickup_from=(today + timedelta(days=3)).isoformat())

    assert set(ids(soon)) == set(public(fleet["cement"]))
    assert set(ids(later)) == set(public(fleet["fruit"]))


def test_posted_day_filters_use_the_tashkent_calendar() -> None:
    # 18:30 UTC is 23:30 in Tashkent (UTC+5): still the 10th. 20:30 UTC is 01:30 on the 11th.
    before_midnight = make_load("before", posted_at=datetime(2026, 6, 10, 18, 30, tzinfo=UTC))
    after_midnight = make_load("after", posted_at=datetime(2026, 6, 10, 20, 30, tzinfo=UTC))

    on_the_11th = get(status="all", posted_from="2026-06-11", posted_to="2026-06-11")
    up_to_the_10th = get(status="all", posted_to="2026-06-10")

    assert ids(on_the_11th) == public(after_midnight)
    assert ids(up_to_the_10th) == public(before_midnight)


# --- bad requests -------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("params", "field"),
    [
        ({"weight_mn": "5"}, "weight_mn"),  # a typo is refused, not ignored
        ({"cargo_type": "gold"}, "cargo_type"),
        ({"truck_type": "rocket"}, "truck_type"),
        ({"status": "pending"}, "status"),
        ({"weight_min": "9", "weight_max": "3"}, "weight_min"),
        ({"price_min": "5"}, "currency"),  # a price without a currency means nothing
        ({"posted_from": "2026-06-20", "posted_to": "2026-06-01"}, "posted_from"),
        ({"posted_from": "yesterday"}, "posted_from"),
        ({"limit": "0"}, "limit"),
        ({"limit": "101"}, "limit"),
        ({"origin": "not a slug!"}, "origin"),
        ({"cursor": "garbage"}, "cursor"),
    ],
)
def test_a_bad_parameter_is_a_400_that_names_it(params: dict[str, str], field: str) -> None:
    response = get(**params)

    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert field in error["details"]


def test_a_cursor_that_is_not_ours_is_refused() -> None:
    forged = "bm90LWEtZGF0ZXwxMg"  # base64url of "not-a-date|12"

    response = get(cursor=forged)

    assert response.status_code == 400
    assert "cursor" in response.json()["error"]["details"]


# --- cursor pagination --------------------------------------------------------------------


def test_paging_follows_the_cursor_without_gaps_or_repeats() -> None:
    now = timezone.now()
    made = [make_load(i, posted_at=now - timedelta(minutes=10 * (i + 1))) for i in range(7)]

    seen: list[str] = []
    cursor = None
    pages = 0
    while True:
        params: dict[str, Any] = {"limit": 3}
        if cursor:
            params["cursor"] = cursor
        body = get(**params).json()
        seen += [row["public_id"] for row in body["results"]]
        cursor = body["next_cursor"]
        pages += 1
        if not cursor:
            break

    assert seen == public(*made)  # newest first, every load exactly once
    assert pages == 3


def test_a_page_that_ends_exactly_at_the_last_load_has_no_next_cursor() -> None:
    for i in range(3):
        make_load(i)

    assert get(limit=3).json()["next_cursor"] is None
    assert get(limit=2).json()["next_cursor"] is not None


def test_new_arrivals_do_not_shift_the_pages_already_being_read() -> None:
    now = timezone.now()
    made = [make_load(i, posted_at=now - timedelta(minutes=10 * (i + 1))) for i in range(6)]

    first = get(limit=2).json()
    make_load("arrival", posted_at=now)  # newer than everything, lands before page one
    second = get(limit=2, cursor=first["next_cursor"]).json()

    # With OFFSET paging the arrival would push made[1] onto page two a second time.
    assert [row["public_id"] for row in first["results"]] == public(*made[:2])
    assert [row["public_id"] for row in second["results"]] == public(*made[2:4])


def test_loads_posted_in_the_same_instant_are_split_by_id_not_lost() -> None:
    moment = timezone.now() - timedelta(hours=1)
    made = [make_load(i, posted_at=moment) for i in range(4)]

    seen: list[str] = []
    cursor = None
    for _ in range(4):
        params: dict[str, Any] = {"limit": 1}
        if cursor:
            params["cursor"] = cursor
        body = get(**params).json()
        seen += [row["public_id"] for row in body["results"]]
        cursor = body["next_cursor"]

    assert seen == public(*sorted(made, key=lambda load: load.pk, reverse=True))
    assert cursor is None


# --- what a load looks like ---------------------------------------------------------------

_LOAD_FIELDS = {
    "public_id",
    "origin",
    "destination",
    "cargo_type",
    "weight_tons",
    "volume_m3",
    "truck_type",
    "price_amount",
    "price_currency",
    "price_negotiable",
    "pickup_date",
    "posted_at",
    "expires_at",
    "status",
}


def test_a_load_has_exactly_the_public_fields_in_the_documented_types() -> None:
    make_load(
        0,
        price_amount=Decimal("1500000.50"),
        price_currency="UZS",
        pickup_date=date(2026, 12, 30),
    )

    row = get().json()["results"][0]

    assert set(row) == _LOAD_FIELDS
    assert row["weight_tons"] == "20.00"  # decimals travel as strings, never as floats
    assert row["price_amount"] == "1500000.50"
    assert row["price_currency"] == "UZS"
    assert row["pickup_date"] == "2026-12-30"
    assert row["posted_at"].endswith("Z")  # UTC; showing Tashkent time is the frontend's job
    assert row["expires_at"].endswith("Z")
    assert set(row["origin"]) == {
        "slug",
        "kind",
        "country_code",
        "name_uz",
        "name_ru",
        "name_en",
        "latitude",
        "longitude",
    }
    assert row["origin"]["slug"] == "tashkent"


def test_missing_values_are_null_not_zero() -> None:
    make_load(0, weight_tons=None, truck_type=None)

    row = get().json()["results"][0]

    assert row["weight_tons"] is None
    assert row["volume_m3"] is None
    assert row["truck_type"] is None
    assert row["price_amount"] is None
    assert row["price_currency"] is None
    assert row["pickup_date"] is None


def test_a_page_costs_one_query_however_many_loads_it_holds(
    django_assert_num_queries: Any,
) -> None:
    for i in range(20):
        make_load(i, origin="fergana", destination="bukhara")

    with django_assert_num_queries(1):
        response = get(limit=20)

    assert len(response.json()["results"]) == 20


# --- one load -----------------------------------------------------------------------------


def test_a_load_can_be_read_by_its_public_id() -> None:
    load = make_load(0, price_amount=Decimal("900"), price_currency="USD")

    response = Client().get(f"{URL}/{load.public_id}")

    assert response.status_code == 200
    body = response.json()
    assert body["public_id"] == str(load.public_id)
    assert body["source"] == "demo"
    assert body["repost_count"] == 0
    assert "parse_confidence" in body
    assert body["origin"]["region"]["slug"] == "tashkent-city"


def test_an_expired_load_stays_readable_so_shared_links_keep_working() -> None:
    now = timezone.now()
    load = make_load(
        0,
        status="expired",
        posted_at=now - timedelta(days=2),
        expires_at=now - timedelta(days=1),
    )

    response = Client().get(f"{URL}/{load.public_id}")

    assert response.status_code == 200
    assert response.json()["status"] == "expired"


@pytest.mark.parametrize("path", [str(uuid4()), "not-a-uuid", "12"])
def test_an_unknown_load_is_a_json_404(path: str) -> None:
    response = Client().get(f"{URL}/{path}")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"
