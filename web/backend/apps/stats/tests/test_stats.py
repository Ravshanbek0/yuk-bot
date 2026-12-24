"""Statistics: the rules in apps/stats/services/figures.py, and the two endpoints."""

from datetime import timedelta
from decimal import Decimal
from typing import Any

import pytest
from django.core.cache import cache
from django.test import Client
from django.utils import timezone

from apps.loads.tests.factories import make_load
from apps.stats.services.figures import MIN_PRICE_SAMPLE, price_figure

# --- the price rule ------------------------------------------------------------------------


def test_a_median_needs_at_least_five_prices() -> None:
    assert MIN_PRICE_SAMPLE == 5

    few = price_figure("UZS", [Decimal(n) for n in (1, 2, 3, 4)])
    enough = price_figure("UZS", [Decimal(n) for n in (1, 2, 3, 4, 5)])

    assert few.median_price is None
    assert few.sample_size == 4  # the size is still reported: "4 loads" is a fact
    assert enough.median_price == Decimal("3.00")
    assert enough.sample_size == 5


def test_the_median_ignores_absurd_values_and_is_rounded_to_cents() -> None:
    typical = [Decimal(n) for n in (100, 110, 120, 130)]

    figure = price_figure("USD", [*typical, Decimal("999999999")])
    # six values: the median is the average of the middle pair, 100 and 110
    even = price_figure("USD", [Decimal("1.00"), Decimal("2.00"), *typical])

    assert figure.median_price == Decimal("120.00")  # a mean would be about 200 million
    assert even.median_price == Decimal("105.00")
    assert figure.median_price is not None
    assert figure.median_price.as_tuple().exponent == -2  # always whole cents


# --- endpoints ----------------------------------------------------------------------------


@pytest.mark.usefixtures("locations")
class TestOverview:
    URL = "/api/v1/stats/overview"

    def test_counts_what_is_on_offer_now_and_says_the_data_is_demo(self) -> None:
        now = timezone.now()
        make_load(1, cargo_type="cement")
        make_load(2, cargo_type="cement", origin="fergana", destination="bukhara")
        make_load(3, cargo_type="metal")
        make_load(4, status="expired", expires_at=now - timedelta(minutes=1))
        make_load(5, posted_at=now - timedelta(days=3), expires_at=now - timedelta(days=2))

        body: Any = Client().get(self.URL).json()

        assert body["active_loads"] == 3
        assert body["active_routes"] == 2  # tashkent->samarkand and fergana->bukhara
        assert body["posted_last_24h"] == 4  # the one posted three days ago is not counted
        assert body["active_by_cargo_type"] == [
            {"cargo_type": "cement", "count": 2},
            {"cargo_type": "metal", "count": 1},
        ]
        assert body["is_demo"] is True
        assert body["data_source"] == "demo"
        assert body["generated_at"].endswith("Z")

    def test_an_empty_database_gives_zeros_not_an_error(self) -> None:
        body = Client().get(self.URL).json()

        assert body["active_loads"] == 0
        assert body["active_by_cargo_type"] == []

    def test_it_is_cached_for_a_few_seconds(self) -> None:
        make_load(1)
        assert Client().get(self.URL).json()["active_loads"] == 1

        make_load(2)
        assert Client().get(self.URL).json()["active_loads"] == 1

        cache.clear()
        assert Client().get(self.URL).json()["active_loads"] == 2


def _priced(label: str, amount: str, currency: str, **overrides: Any) -> None:
    make_load(label, price_amount=Decimal(amount), price_currency=currency, **overrides)


@pytest.mark.usefixtures("locations")
class TestRoutes:
    URL = "/api/v1/stats/routes"

    def test_busiest_route_first_with_a_median_per_currency(self) -> None:
        for i, amount in enumerate((3_000_000, 3_200_000, 3_400_000, 3_600_000, 9_000_000)):
            _priced(f"uzs{i}", str(amount), "UZS")
        make_load("other", origin="fergana", destination="bukhara")

        body: Any = Client().get(self.URL).json()

        assert [(r["origin"]["slug"], r["destination"]["slug"]) for r in body["routes"]] == [
            ("tashkent", "samarkand"),
            ("fergana", "bukhara"),
        ]
        top = body["routes"][0]
        assert top["loads"] == 5
        assert top["prices"] == [
            {"currency": "UZS", "sample_size": 5, "median_price": "3400000.00"}
        ]
        assert body["window_days"] == 30
        assert body["is_demo"] is True

    def test_sums_and_dollars_are_never_mixed(self) -> None:
        for i in range(6):
            _priced(f"uzs{i}", "3000000", "UZS")
        for i in range(5):
            _priced(f"usd{i}", "400", "USD")

        prices = Client().get(self.URL).json()["routes"][0]["prices"]

        by_currency = {p["currency"]: p for p in prices}
        assert by_currency["UZS"] == {
            "currency": "UZS",
            "sample_size": 6,
            "median_price": "3000000.00",
        }
        assert by_currency["USD"] == {"currency": "USD", "sample_size": 5, "median_price": "400.00"}

    def test_too_few_priced_loads_hide_the_price_but_keep_the_count(self) -> None:
        for i in range(4):
            _priced(f"p{i}", "3000000", "UZS")
        make_load("negotiable", price_negotiable=True)  # no price: in the count, not the median

        route = Client().get(self.URL).json()["routes"][0]

        assert route["loads"] == 5
        assert route["prices"] == [{"currency": "UZS", "sample_size": 4, "median_price": None}]

    def test_a_route_without_any_price_has_an_empty_price_list(self) -> None:
        make_load("a")
        make_load("b")

        assert Client().get(self.URL).json()["routes"][0]["prices"] == []

    def test_expired_loads_still_count_because_history_is_what_a_route_is_judged_on(
        self,
    ) -> None:
        now = timezone.now()
        make_load(
            "old",
            status="expired",
            posted_at=now - timedelta(days=5),
            expires_at=now - timedelta(days=4),
        )

        assert Client().get(self.URL).json()["routes"][0]["loads"] == 1

    def test_the_window_and_the_limit_are_honoured(self) -> None:
        now = timezone.now()
        make_load("recent")
        make_load(
            "old",
            origin="fergana",
            destination="bukhara",
            status="expired",
            posted_at=now - timedelta(days=20),
            expires_at=now - timedelta(days=19),
        )

        week = Client().get(self.URL, {"days": 7}).json()
        month = Client().get(self.URL, {"days": 30}).json()
        one = Client().get(self.URL, {"days": 30, "limit": 1}).json()

        assert len(week["routes"]) == 1
        assert week["window_days"] == 7
        assert len(month["routes"]) == 2
        assert len(one["routes"]) == 1

    @pytest.mark.parametrize(
        "params",
        [{"days": "0"}, {"days": "91"}, {"limit": "0"}, {"limit": "51"}, {"period": "7"}],
    )
    def test_bad_parameters_are_a_400(self, params: dict[str, str]) -> None:
        assert Client().get(self.URL, params).status_code == 400

    def test_no_loads_gives_an_empty_list(self) -> None:
        body = Client().get(self.URL).json()

        assert body["routes"] == []
