"""Reading loads: filters, keyset pagination, the per-route summary for the map.

All of it is plain ORM so that each query can be read, explained and indexed. The list is
ordered newest first by `(posted_at, id)`; the cursor is the last row's pair, and the next
page is "strictly before that pair". Unlike OFFSET this does not slow down on later pages
and does not skip or repeat rows when new loads arrive while someone is paging.
"""

import base64
import binascii
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from django.db.models import Count, Max, Q, QuerySet
from django.utils import timezone

from apps.geo.models import Location
from apps.loads.models import Load, LoadStatus

TASHKENT = ZoneInfo("Asia/Tashkent")


class InvalidCursor(ValueError):
    pass


def filtered_loads(params: dict[str, Any], now: datetime | None = None) -> QuerySet[Load]:
    now = now or timezone.now()
    qs = Load.objects.all()

    status = params.get("status", "active")
    if status == "active":
        # `expires_at` is checked too, so the API stays right even if the sweeper is late.
        qs = qs.filter(status=LoadStatus.ACTIVE, expires_at__gt=now)
    elif status == "expired":
        qs = qs.filter(status=LoadStatus.EXPIRED)

    exact = {
        "origin": "origin__slug",
        "destination": "destination__slug",
        "origin_region": "origin__region__slug",
        "destination_region": "destination__region__slug",
        "cargo_type": "cargo_type",
        "truck_type": "truck_type",
        "currency": "price_currency",
        "weight_min": "weight_tons__gte",
        "weight_max": "weight_tons__lte",
        "price_min": "price_amount__gte",
        "price_max": "price_amount__lte",
        "pickup_from": "pickup_date__gte",
        "pickup_to": "pickup_date__lte",
    }
    qs = qs.filter(**{lookup: params[name] for name, lookup in exact.items() if name in params})

    if "posted_from" in params:
        start = datetime.combine(params["posted_from"], time.min, TASHKENT)
        qs = qs.filter(posted_at__gte=start)
    if "posted_to" in params:
        end = datetime.combine(params["posted_to"] + timedelta(days=1), time.min, TASHKENT)
        qs = qs.filter(posted_at__lt=end)
    return qs


# -- the list -----------------------------------------------------------------------------


@dataclass(frozen=True)
class Page:
    items: list[Load]
    next_cursor: str | None


def encode_cursor(load: Load) -> str:
    raw = f"{load.posted_at.isoformat()}|{load.pk}".encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def decode_cursor(cursor: str) -> tuple[datetime, int]:
    try:
        raw = base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4)).decode()
        posted, pk = raw.rsplit("|", 1)
        moment = datetime.fromisoformat(posted)
        if moment.tzinfo is None:
            raise ValueError("naive time")
        return moment, int(pk)
    except (binascii.Error, UnicodeDecodeError, ValueError) as error:
        raise InvalidCursor("Not a cursor returned by this API.") from error


def load_page(qs: QuerySet[Load], *, limit: int, cursor: str | None = None) -> Page:
    qs = qs.select_related("origin", "destination").order_by("-posted_at", "-id")
    if cursor:
        posted_at, pk = decode_cursor(cursor)
        qs = qs.filter(Q(posted_at__lt=posted_at) | Q(posted_at=posted_at, id__lt=pk))
    rows = list(qs[: limit + 1])
    items = rows[:limit]
    return Page(items=items, next_cursor=encode_cursor(items[-1]) if len(rows) > limit else None)


# -- the map ------------------------------------------------------------------------------


@dataclass(frozen=True)
class RouteCount:
    origin: str
    destination: str
    count: int
    latest_posted_at: datetime


@dataclass(frozen=True)
class RouteMap:
    generated_at: datetime
    total_loads: int
    places: list[Location]
    routes: list[RouteCount]


def route_map(params: dict[str, Any], now: datetime | None = None) -> RouteMap:
    now = now or timezone.now()
    rows = list(
        filtered_loads({**params, "status": "active"}, now)
        .values("origin_id", "destination_id")
        .annotate(count=Count("id"), latest=Max("posted_at"))
        .order_by("-count", "origin_id", "destination_id")
    )
    place_ids = {row["origin_id"] for row in rows} | {row["destination_id"] for row in rows}
    places = list(Location.objects.filter(id__in=place_ids).order_by("slug"))
    slug = {place.pk: place.slug for place in places}
    routes = [
        RouteCount(slug[row["origin_id"]], slug[row["destination_id"]], row["count"], row["latest"])
        for row in rows
    ]
    return RouteMap(
        generated_at=now,
        total_loads=sum(route.count for route in routes),
        places=places,
        routes=routes,
    )
