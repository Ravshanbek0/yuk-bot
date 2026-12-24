import hashlib
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

from django.db import connection

from apps.ingest.types import SourceLoad

NOW = datetime(2026, 12, 24, 12, 0, tzinfo=UTC)


def ref(label: str | int) -> str:
    """A valid opaque source reference for a test label."""
    return hashlib.sha256(f"test|{label}".encode()).hexdigest()


def make_record(label: str | int = 0, **overrides: Any) -> SourceLoad:
    """A valid record: cement, Tashkent to Samarkand, 20 t, posted two hours before NOW."""
    fields: dict[str, Any] = {
        "source_ref": ref(label),
        "origin": "Toshkent",
        "destination": "Samarqand",
        "cargo_type": "Sement",
        "truck_type": "fura",
        "weight_tons": Decimal("20"),
        "posted_at": NOW - timedelta(hours=2),
    }
    fields.update(overrides)
    return SourceLoad(**fields)


def database_text() -> list[tuple[str, str]]:
    """Every row of every table, as the text PostgreSQL would print it: (table, row)."""
    rows: list[tuple[str, str]] = []
    with connection.cursor() as cursor:
        for table in connection.introspection.table_names(cursor):
            cursor.execute(f'SELECT t::text FROM "{table}" t')  # noqa: S608
            rows.extend((table, row) for (row,) in cursor.fetchall())
    return rows
