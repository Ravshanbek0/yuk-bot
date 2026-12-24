"""Deterministic generator of synthetic freight posts.

The same configuration and the same `now` always produce the same posts, in the same
order, with the same references. Time is relative to `now`, so a freshly seeded demo
never looks stale. The shape of the data is meant to look alive, not to measure
anything: a few busy corridors and many quiet ones, a weekly rhythm (busy mid-week,
quiet Sunday), a daily rhythm in Tashkent time, and about one post in eight repeated
later, as dispatchers do, so that de-duplication has real work to do.
"""

import hashlib
import math
import random
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from itertools import accumulate
from typing import Literal
from zoneinfo import ZoneInfo

from apps.ingest.sources.demo.catalogue import Place, load_catalogue, road_distance_km
from apps.ingest.sources.demo.messages import MessageFacts, fake_name, fake_phone, render_message
from apps.ingest.sources.demo.profiles import (
    CARGO,
    HOUR_WEIGHTS,
    MIN_BILLED_KM,
    STYLE_WEIGHTS,
    STYLES,
    TRUCKS,
    USD_STEP,
    UZS_STEP,
    WEEKDAY_FACTOR,
    CargoProfile,
)
from apps.ingest.types import SourceLoad

TASHKENT = ZoneInfo("Asia/Tashkent")

_DISTANCE_SCALE_KM = 450.0  # how fast domestic demand falls with distance
# Hubs pull harder than their size alone: with 1.0 the busiest ten corridors carry 4.6% of
# domestic volume, with 1.7 they carry 16.6% and half the volume sits on about 2% of the
# corridors (computed from the pair weights, see docs/DECISIONS.md).
_HUB_EXPONENT = 1.7
_EXPORT_SHARE = 0.65  # of foreign loads, the part that leaves Uzbekistan
_MIN_LIFETIME = timedelta(hours=12)
_MAX_REPOST_DELAY_MINUTES = 600
_CARGO_WEIGHTS = [profile.share for profile in CARGO]

CurrencyCode = Literal["UZS", "USD"]


@dataclass(frozen=True)
class DemoConfig:
    seed: int = 42
    days: int = 90
    loads_per_day: float = 400.0  # mean unique loads on a day with weekday factor 1.0
    repost_share: float = 0.12
    foreign_share: float = 0.12


@dataclass(frozen=True)
class _Truth:
    """The facts of one load, before any message is written about it."""

    origin: Place
    destination: Place
    cargo_code: str
    cargo_profile: CargoProfile | None  # None when the message does not name the cargo
    truck_code: str | None  # None when the message does not name the truck
    weight_tons: Decimal | None
    volume_m3: Decimal | None
    price_amount: Decimal | None
    price_currency: CurrencyCode | None
    price_negotiable: bool
    pickup_date: date | None
    expires_at: datetime


class DemoGenerator:
    def __init__(self, config: DemoConfig, now: datetime) -> None:
        self.config = config
        self.now = now.astimezone(UTC)
        self.rng = random.Random(config.seed)  # noqa: S311  (demo data, not security)
        self._pairs, self._cumulative = self._build_pairs()

    # -- public ---------------------------------------------------------------------

    def loads(self) -> list[SourceLoad]:
        """All posts, oldest first, reposts included."""
        records: list[SourceLoad] = []
        for index, posted_at in enumerate(self._arrivals()):
            truth = self._make_truth(posted_at)
            records.append(self._render(truth, index, 0, posted_at))
            if self.rng.random() < self.config.repost_share:
                for variant in range(1, self.rng.choice((1, 1, 1, 2)) + 1):
                    later = posted_at + timedelta(
                        minutes=self.rng.uniform(15, _MAX_REPOST_DELAY_MINUTES)
                    )
                    if later <= self.now:
                        records.append(self._render(truth, index, variant, later))
        records.sort(key=lambda record: (record.posted_at, record.source_ref))
        return records

    def live_load(self, posted_at: datetime, lifetime: timedelta) -> SourceLoad:
        """One new post made at `posted_at` for the live demo, open for `lifetime`.

        The route and facts are drawn the same way as for the history (same hubs, same
        prices), but the random sequence depends on the moment, so every call gives a
        different load and the same moment always gives the same one. The reference is
        derived from the moment too, so releasing it twice is harmless (ingestion is
        idempotent) and it can never equal a history reference.
        """
        stamp = posted_at.astimezone(UTC)
        self.rng = random.Random(f"{self.config.seed}|live|{stamp.isoformat()}")  # noqa: S311
        truth = replace(self._make_truth(stamp), expires_at=stamp + lifetime)
        return self._render(truth, int(stamp.timestamp() * 1_000_000), 0, stamp)

    # -- when posts arrive ------------------------------------------------------------

    def _arrivals(self) -> list[datetime]:
        start = self.now - timedelta(days=self.config.days)
        day = start.astimezone(TASHKENT).date()
        last_day = self.now.astimezone(TASHKENT).date()
        arrivals: list[datetime] = []
        while day <= last_day:
            mean = self.config.loads_per_day * WEEKDAY_FACTOR[day.weekday()]
            count = max(0, round(self.rng.gauss(mean, math.sqrt(mean))))
            for hour in self.rng.choices(range(24), weights=HOUR_WEIGHTS, k=count):
                local = datetime.combine(
                    day, time(hour, self.rng.randrange(60), self.rng.randrange(60)), TASHKENT
                )
                moment = local.astimezone(UTC)
                if start <= moment <= self.now:
                    arrivals.append(moment)
            day += timedelta(days=1)
        arrivals.sort()
        return arrivals

    # -- which route ------------------------------------------------------------------

    def _build_pairs(self) -> tuple[list[tuple[Place, Place]], list[float]]:
        places = load_catalogue()
        domestic = [p for p in places if not p.is_foreign]
        foreign = [p for p in places if p.is_foreign]

        pairs: list[tuple[Place, Place]] = []
        weights: list[float] = []
        for origin in domestic:
            for destination in domestic:
                if origin is not destination:
                    distance = road_distance_km(origin, destination)
                    pairs.append((origin, destination))
                    weights.append(
                        (origin.weight * destination.weight) ** _HUB_EXPONENT
                        * math.exp(-distance / _DISTANCE_SCALE_KM)
                    )
        domestic_total = sum(weights)

        foreign_pairs: list[tuple[Place, Place]] = []
        foreign_weights: list[float] = []
        for home in domestic:
            for abroad in foreign:
                base = (home.weight * abroad.weight) ** _HUB_EXPONENT
                foreign_pairs += [(home, abroad), (abroad, home)]
                foreign_weights += [base * _EXPORT_SHARE, base * (1 - _EXPORT_SHARE)]
        # Scale so foreign routes make up exactly `foreign_share` of all loads.
        target = domestic_total * self.config.foreign_share / (1 - self.config.foreign_share)
        scale = target / sum(foreign_weights)
        pairs += foreign_pairs
        weights += [weight * scale for weight in foreign_weights]
        return pairs, list(accumulate(weights))

    def _pick_route(self) -> tuple[Place, Place]:
        return self.rng.choices(self._pairs, cum_weights=self._cumulative, k=1)[0]

    # -- what is carried, how much, for how much ----------------------------------------

    def _make_truth(self, posted_at: datetime) -> _Truth:
        rng = self.rng
        origin, destination = self._pick_route()
        profile = rng.choices(CARGO, weights=_CARGO_WEIGHTS, k=1)[0]
        truck_codes, truck_weights = zip(*profile.trucks, strict=True)
        truck = TRUCKS[rng.choices(truck_codes, weights=truck_weights, k=1)[0]]

        low, high, mode = truck.weight_range
        raw_weight = rng.triangular(low, high, mode)
        step = 0.5 if rng.random() < 0.75 else 0.1
        weight = Decimal(str(max(low, round(raw_weight / step) * step))).quantize(Decimal("0.1"))

        volume = None
        if rng.random() < 0.35:
            cubic = float(weight) * rng.uniform(*profile.m3_per_ton)
            volume = Decimal(str(round(min(cubic, 120.0), 1)))

        price_amount, price_currency, negotiable = self._price(origin, destination, truck.code)
        pickup, expires_at = self._schedule(posted_at)

        # A few messages do not name the cargo or the truck, or give no weight: those
        # values stay missing, and the cargo is stored as "other".
        cargo_named = rng.random() > 0.04
        return _Truth(
            origin=origin,
            destination=destination,
            cargo_code=profile.code if cargo_named else "other",
            cargo_profile=profile if cargo_named else None,
            truck_code=truck.code if rng.random() > 0.08 else None,
            weight_tons=weight if rng.random() > 0.06 else None,
            volume_m3=volume,
            price_amount=price_amount,
            price_currency=price_currency,
            price_negotiable=negotiable,
            pickup_date=pickup,
            expires_at=expires_at,
        )

    def _price(
        self, origin: Place, destination: Place, truck_code: str
    ) -> tuple[Decimal | None, CurrencyCode | None, bool]:
        rng = self.rng
        international = origin.is_foreign or destination.is_foreign
        usd = rng.random() < (0.92 if international else 0.04)
        currency: CurrencyCode = "USD" if usd else "UZS"
        truck = TRUCKS[truck_code]
        distance = max(road_distance_km(origin, destination), MIN_BILLED_KM)
        rate = truck.usd_per_km if usd else truck.uzs_per_km
        step = USD_STEP if usd else UZS_STEP
        amount = max(step, round(distance * rate * rng.uniform(0.85, 1.2) / step) * step)

        roll = rng.random()
        if roll < 0.22:
            return None, None, True  # "kelishiladi"
        if roll < 0.30:
            return Decimal(amount), currency, True  # a price, open to haggling
        if roll < 0.42:
            return None, None, False  # price not mentioned
        return Decimal(amount), currency, False

    def _schedule(self, posted_at: datetime) -> tuple[date | None, datetime]:
        rng = self.rng
        if rng.random() < 0.65:
            pickup = posted_at.astimezone(TASHKENT).date() + timedelta(
                days=rng.choice((0, 0, 1, 1, 1, 2, 3))
            )
            expires_at = datetime.combine(pickup, time(23, 59), TASHKENT).astimezone(UTC)
        else:
            pickup = None
            expires_at = posted_at + timedelta(hours=rng.uniform(24, 72))
        return pickup, max(expires_at, posted_at + _MIN_LIFETIME)

    # -- writing the post ---------------------------------------------------------------

    def _render(self, truth: _Truth, index: int, variant: int, posted_at: datetime) -> SourceLoad:
        rng = self.rng
        style = rng.choices(STYLES, weights=STYLE_WEIGHTS, k=1)[0]
        origin_text = truth.origin.text_for(style, rng)
        destination_text = truth.destination.text_for(style, rng)
        cargo_word = rng.choice(truth.cargo_profile.words(style)) if truth.cargo_profile else None
        truck_word = rng.choice(TRUCKS[truck].words(style)) if (truck := truth.truck_code) else None

        offset = None
        if truth.pickup_date is not None:
            days = (truth.pickup_date - posted_at.astimezone(TASHKENT).date()).days
            offset = days if days >= 0 else None
        phone, name = fake_phone(rng), fake_name(rng, style)
        text = render_message(
            MessageFacts(
                origin=origin_text,
                destination=destination_text,
                cargo=cargo_word,
                weight_tons=truth.weight_tons,
                truck=truck_word,
                price_amount=truth.price_amount,
                price_currency=truth.price_currency,
                price_negotiable=truth.price_negotiable,
                pickup_offset_days=offset,
                pickup_date=truth.pickup_date,
            ),
            style,
            phone,
            name,
            rng,
        )
        reference = hashlib.sha256(
            f"demo|{self.config.seed}|{index}|{variant}".encode()
        ).hexdigest()
        return SourceLoad(
            source_ref=reference,
            origin=origin_text,
            destination=destination_text,
            cargo_type=cargo_word,
            truck_type=truck_word,
            weight_tons=truth.weight_tons,
            volume_m3=truth.volume_m3,
            price_amount=truth.price_amount,
            price_currency=truth.price_currency,
            price_negotiable=truth.price_negotiable,
            pickup_date=truth.pickup_date,
            posted_at=posted_at,
            expires_at=truth.expires_at,
            parse_confidence=None if rng.random() < 0.05 else round(rng.uniform(0.80, 0.99), 2),
            raw_text=text,
            contact=phone,
        )
