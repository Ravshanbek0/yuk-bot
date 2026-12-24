import hashlib
from datetime import timedelta
from decimal import Decimal
from typing import Any

from django.utils import timezone

from apps.geo.models import Location
from apps.loads.models import Load


def ref(label: str | int) -> str:
    return hashlib.sha256(f"load-test|{label}".encode()).hexdigest()


def place(slug: str) -> Location:
    return Location.objects.get(slug=slug)


def make_load(label: str | int = 0, **overrides: Any) -> Load:
    """An active cement load, Tashkent to Samarkand, 20 t, posted two hours ago.

    It is written straight to the table, so a test controls every value and the clock;
    ingestion has its own tests. `origin` and `destination` may be slugs.
    """
    now = timezone.now()
    fields: dict[str, Any] = {
        "source": "demo",
        "source_ref": ref(label),
        "origin": "tashkent",
        "destination": "samarkand",
        "cargo_type": "cement",
        "truck_type": "fura",
        "weight_tons": Decimal("20"),
        "posted_at": now - timedelta(hours=2),
        "expires_at": now + timedelta(hours=4),
        "status": "active",
        "fingerprint": ref(f"fingerprint|{label}"),
    }
    fields.update(overrides)
    for side in ("origin", "destination"):
        if isinstance(fields[side], str):
            fields[side] = place(fields[side])
    return Load.objects.create(**fields)
