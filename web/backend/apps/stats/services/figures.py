"""Statistics over loads. The rules, each covered by a test:

* Medians, not means: a few absurd prices must not move the figure.
* Every price figure carries its sample size, and is withheld (null) below MIN_PRICE_SAMPLE
  priced loads: a median of three numbers looks like knowledge and is not.
* Currencies are never mixed: sums and dollars get separate figures.
* A load without a price (negotiable, or not stated) is not in any price figure.
"""

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from functools import reduce
from operator import or_
from statistics import median

from django.db.models import Count, Q
from django.utils import timezone

from apps.geo.models import Location
from apps.loads.models import Currency, Load, LoadStatus

MIN_PRICE_SAMPLE = 5
_CENTS = Decimal("0.01")


@dataclass(frozen=True)
class CargoCount:
    cargo_type: str
    count: int


@dataclass(frozen=True)
class Overview:
    generated_at: datetime
    active_loads: int
    active_routes: int
    posted_last_24h: int
    active_by_cargo_type: list[CargoCount]


@dataclass(frozen=True)
class PriceFigure:
    currency: str
    sample_size: int
    median_price: Decimal | None


@dataclass(frozen=True)
class RouteFigure:
    origin: Location
    destination: Location
    loads: int
    prices: list[PriceFigure]


@dataclass(frozen=True)
class RouteStats:
    generated_at: datetime
    window_days: int
    routes: list[RouteFigure]


def price_figure(currency: str, amounts: Sequence[Decimal]) -> PriceFigure:
    """The median of `amounts`, or None when there are too few to say anything."""
    size = len(amounts)
    if size < MIN_PRICE_SAMPLE:
        return PriceFigure(currency, size, None)
    return PriceFigure(currency, size, Decimal(median(amounts)).quantize(_CENTS))


def overview(now: datetime | None = None) -> Overview:
    now = now or timezone.now()
    active = Load.objects.filter(status=LoadStatus.ACTIVE, expires_at__gt=now)
    by_cargo = (
        active.values("cargo_type").annotate(count=Count("id")).order_by("-count", "cargo_type")
    )
    return Overview(
        generated_at=now,
        active_loads=active.count(),
        active_routes=active.values("origin_id", "destination_id").distinct().count(),
        posted_last_24h=Load.objects.filter(posted_at__gte=now - timedelta(hours=24)).count(),
        active_by_cargo_type=[CargoCount(row["cargo_type"], row["count"]) for row in by_cargo],
    )


def busiest_routes(days: int, limit: int, now: datetime | None = None) -> RouteStats:
    now = now or timezone.now()
    since = now - timedelta(days=days)
    window = Load.objects.filter(posted_at__gte=since, posted_at__lte=now)

    top = list(
        window.values("origin_id", "destination_id")
        .annotate(loads=Count("id"))
        .order_by("-loads", "origin_id", "destination_id")[:limit]
    )
    if not top:
        return RouteStats(generated_at=now, window_days=days, routes=[])

    on_these_routes = reduce(
        or_, (Q(origin_id=row["origin_id"], destination_id=row["destination_id"]) for row in top)
    )
    amounts: dict[tuple[int, int, str], list[Decimal]] = defaultdict(list)
    priced = window.filter(on_these_routes, price_amount__isnull=False)
    for origin_id, destination_id, currency, amount in priced.values_list(
        "origin_id", "destination_id", "price_currency", "price_amount"
    ):
        if currency is not None and amount is not None:  # both are set together (a constraint)
            amounts[(origin_id, destination_id, currency)].append(amount)

    places = Location.objects.in_bulk(
        {row["origin_id"] for row in top} | {row["destination_id"] for row in top}
    )
    routes = []
    for row in top:
        prices = [
            price_figure(currency, amounts[(row["origin_id"], row["destination_id"], currency)])
            for currency in Currency.values
            if (row["origin_id"], row["destination_id"], currency) in amounts
        ]
        routes.append(
            RouteFigure(
                origin=places[row["origin_id"]],
                destination=places[row["destination_id"]],
                loads=row["loads"],
                prices=prices,
            )
        )
    return RouteStats(generated_at=now, window_days=days, routes=routes)
