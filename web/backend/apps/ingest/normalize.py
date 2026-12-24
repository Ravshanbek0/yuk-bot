"""Turn a validated `SourceLoad` into a `CleanLoad`, or say why it cannot be one.

`CleanLoad` is the privacy boundary. It has no text field at all: places are ids, cargo
and truck are codes, everything else is a number or a date. Whatever personal data a
record carried (`raw_text`, `contact`, a phone number typed into a place field) stops
here, because there is simply no attribute to put it in.
"""

import hashlib
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum

from apps.geo.services.resolve import LocationResolver
from apps.ingest.privacy import redact
from apps.ingest.types import SourceLoad
from apps.loads.vocab import CargoType, TruckType, classify_cargo, classify_truck

# A load without an expiry lives as long as the existing bot keeps listings active.
DEFAULT_LIFETIME = timedelta(hours=48)
# Tolerance for sources whose clock runs slightly ahead.
CLOCK_SKEW = timedelta(minutes=5)

_FINGERPRINT_VERSION = "v1"
_ONE_DECIMAL = Decimal("0.1")


class RejectReason(StrEnum):
    UNKNOWN_ORIGIN = "unknown_origin"
    MISSING_DESTINATION = "missing_destination"
    UNKNOWN_DESTINATION = "unknown_destination"
    SAME_PLACE = "same_place"
    POSTED_IN_FUTURE = "posted_in_future"


@dataclass(frozen=True)
class CleanLoad:
    source_ref: str
    origin_id: int
    destination_id: int
    cargo_type: CargoType
    weight_tons: Decimal | None
    volume_m3: Decimal | None
    truck_type: TruckType | None
    price_amount: Decimal | None
    price_currency: str | None
    price_negotiable: bool
    pickup_date: date | None
    posted_at: datetime
    expires_at: datetime
    parse_confidence: float | None
    fingerprint: str


def fingerprint(
    origin_id: int,
    destination_id: int,
    cargo_type: CargoType,
    weight_tons: Decimal | None,
    truck_type: TruckType | None,
) -> str:
    """Identify "the same load posted again".

    SHA-256 of: version, origin id, destination id, cargo code, weight rounded to 0.1 t
    ("-" if unknown), truck code ("-" if unknown). Two posts with the same fingerprint
    within DEDUP_WINDOW (apps/ingest/services.py) are one load.

    The phone number is deliberately not part of it. The existing bot hashes the phone
    into its key, but a 9-digit number can be brute-forced from an unsalted hash, so
    that value is a phone number in disguise. Without the phone, two different shippers
    posting the same route, cargo, weight and truck inside the window are merged; that
    is the accepted price of keeping personal data out.
    """
    weight = "-" if weight_tons is None else str(weight_tons.quantize(_ONE_DECIMAL, ROUND_HALF_UP))
    parts = [
        _FINGERPRINT_VERSION,
        str(origin_id),
        str(destination_id),
        cargo_type.value,
        weight,
        truck_type.value if truck_type else "-",
    ]
    return hashlib.sha256("|".join(parts).encode()).hexdigest()


def clean_record(
    record: SourceLoad, resolver: LocationResolver, now: datetime
) -> CleanLoad | RejectReason:
    # Text that still reaches this point is stripped of personal data before it is looked up.
    origin_id = resolver.resolve(redact(record.origin))
    if origin_id is None:
        return RejectReason.UNKNOWN_ORIGIN
    if record.destination is None:
        return RejectReason.MISSING_DESTINATION
    destination_id = resolver.resolve(redact(record.destination))
    if destination_id is None:
        return RejectReason.UNKNOWN_DESTINATION
    if origin_id == destination_id:
        return RejectReason.SAME_PLACE

    posted_at = record.posted_at.astimezone(UTC)
    if posted_at > now + CLOCK_SKEW:
        return RejectReason.POSTED_IN_FUTURE
    expires_at = (record.expires_at or posted_at + DEFAULT_LIFETIME).astimezone(UTC)

    cargo_type = classify_cargo(redact(record.cargo_type) if record.cargo_type else None)
    truck_type = classify_truck(redact(record.truck_type) if record.truck_type else None)

    return CleanLoad(
        source_ref=record.source_ref,
        origin_id=origin_id,
        destination_id=destination_id,
        cargo_type=cargo_type,
        weight_tons=record.weight_tons,
        volume_m3=record.volume_m3,
        truck_type=truck_type,
        price_amount=record.price_amount,
        price_currency=record.price_currency,
        price_negotiable=record.price_negotiable,
        pickup_date=record.pickup_date,
        posted_at=posted_at,
        expires_at=expires_at,
        parse_confidence=record.parse_confidence,
        fingerprint=fingerprint(
            origin_id, destination_id, cargo_type, record.weight_tons, truck_type
        ),
    )
