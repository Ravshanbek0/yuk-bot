"""Ingestion: validated records in, loads in the database out.

Guarantees, each covered by a test:

* Idempotent. Running the same records twice creates nothing the second time
  (`source_ref` is unique per source; the database enforces it, this code checks first).
* Duplicates are folded. A repost with the same fingerprint within DEDUP_WINDOW of the
  load it repeats raises that load's `repost_count` instead of becoming a second row.
* Serialised. One advisory lock per batch means two ingesters cannot both decide
  "this is new" for the same load. Readers are never blocked by it.
* Nothing personal is kept or logged. Records are reduced to `CleanLoad` first, and log
  lines carry counts and the first 8 characters of an opaque reference, never text.
* Events after commit. `on_created` runs only once the transaction has committed, so a
  live-stream subscriber can never be told about a load it cannot yet fetch.
"""

import logging
import uuid
from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from itertools import batched

from django.db import connection, transaction
from django.db.models import F
from django.utils import timezone

from apps.geo.services.resolve import LocationResolver
from apps.ingest.normalize import CleanLoad, RejectReason, clean_record
from apps.ingest.sources.base import LoadSource
from apps.ingest.types import SourceLoad
from apps.loads.models import Load, LoadStatus

logger = logging.getLogger(__name__)

# Two posts of the same fingerprint closer together than this are one load. The window is
# measured on the time the load was posted, not on when we ingested it (the existing bot
# uses ingestion time, so after a backlog import old posts look new). It is anchored at
# the first post: it does not slide forward with every repost.
DEDUP_WINDOW = timedelta(hours=48)

# Arbitrary constant naming "the ingestion lock" for pg_advisory_xact_lock.
_INGEST_LOCK = 0x4C464D49
# Fixed namespace so a load's public id is derived from its source reference: the same
# record always gets the same URL, across reseeds and restarts.
_PUBLIC_ID_NAMESPACE = uuid.UUID("5a1c2f0e-7b0c-4d58-9a7e-3f1d2c6b8e41")


@dataclass
class IngestReport:
    received: int = 0
    created: int = 0
    duplicates: int = 0
    already_ingested: int = 0
    rejected: Counter[str] = field(default_factory=Counter)

    @property
    def rejected_total(self) -> int:
        return sum(self.rejected.values())


@dataclass
class _Anchor:
    """A load that later posts of the same fingerprint may be folded into."""

    posted_at: datetime
    load_id: int | None = None  # already in the database
    pending: Load | None = None  # created in this batch, not yet inserted


def ingest_from(
    source: LoadSource,
    *,
    now: datetime | None = None,
    on_created: Callable[[list[Load]], None] | None = None,
) -> IngestReport:
    return ingest(source.fetch(), source=source.name, now=now, on_created=on_created)


def ingest(
    records: Iterable[SourceLoad],
    *,
    source: str,
    now: datetime | None = None,
    on_created: Callable[[list[Load]], None] | None = None,
    batch_size: int = 1000,
) -> IngestReport:
    now = now or timezone.now()
    resolver = LocationResolver.from_database()
    report = IngestReport()

    for batch in batched(records, batch_size):
        cleaned: list[CleanLoad] = []
        for record in batch:
            report.received += 1
            result = clean_record(record, resolver, now)
            if isinstance(result, RejectReason):
                report.rejected[result.value] += 1
                logger.debug("rejected ref=%s reason=%s", record.source_ref[:8], result.value)
            else:
                cleaned.append(result)
        _store(cleaned, source, now, report, on_created)

    logger.info(
        "ingest source=%s received=%d created=%d duplicates=%d already_ingested=%d rejected=%s",
        source,
        report.received,
        report.created,
        report.duplicates,
        report.already_ingested,
        dict(report.rejected),
    )
    return report


@transaction.atomic
def _store(
    cleaned: list[CleanLoad],
    source: str,
    now: datetime,
    report: IngestReport,
    on_created: Callable[[list[Load]], None] | None,
) -> None:
    if not cleaned:
        return
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(%s)", [_INGEST_LOCK])

    known = set(
        Load.objects.filter(
            source=source, source_ref__in=[item.source_ref for item in cleaned]
        ).values_list("source_ref", flat=True)
    )
    fresh: dict[str, CleanLoad] = {}
    # Oldest first, so the earliest post of a group becomes the load and the rest repeat it.
    for item in sorted(cleaned, key=lambda item: (item.posted_at, item.source_ref)):
        if item.source_ref in known or item.source_ref in fresh:
            report.already_ingested += 1
        else:
            fresh[item.source_ref] = item
    if not fresh:
        return

    anchors = _existing_anchors(list(fresh.values()))
    created: list[Load] = []
    folded_into_existing: Counter[int] = Counter()

    for item in fresh.values():
        anchor = _find_anchor(anchors.get(item.fingerprint, []), item.posted_at)
        if anchor is None:
            load = _build_load(item, source, now)
            created.append(load)
            anchors.setdefault(item.fingerprint, []).append(_Anchor(item.posted_at, pending=load))
            continue
        report.duplicates += 1
        if anchor.pending is not None:
            anchor.pending.repost_count += 1
        elif anchor.load_id is not None:
            folded_into_existing[anchor.load_id] += 1

    Load.objects.bulk_create(created)
    for load_id, extra in folded_into_existing.items():
        Load.objects.filter(pk=load_id).update(repost_count=F("repost_count") + extra)
    report.created += len(created)

    if created and on_created is not None:
        transaction.on_commit(lambda: on_created(created))


def _existing_anchors(items: list[CleanLoad]) -> dict[str, list[_Anchor]]:
    rows = Load.objects.filter(
        fingerprint__in={item.fingerprint for item in items},
        posted_at__range=(
            min(item.posted_at for item in items) - DEDUP_WINDOW,
            max(item.posted_at for item in items) + DEDUP_WINDOW,
        ),
    ).values_list("pk", "fingerprint", "posted_at")
    anchors: dict[str, list[_Anchor]] = {}
    for pk, fingerprint, posted_at in rows:
        anchors.setdefault(fingerprint, []).append(_Anchor(posted_at, load_id=pk))
    return anchors


def _find_anchor(candidates: list[_Anchor], posted_at: datetime) -> _Anchor | None:
    for anchor in candidates:
        if abs(posted_at - anchor.posted_at) <= DEDUP_WINDOW:
            return anchor
    return None


def _build_load(item: CleanLoad, source: str, now: datetime) -> Load:
    return Load(
        public_id=uuid.uuid5(_PUBLIC_ID_NAMESPACE, f"{source}:{item.source_ref}"),
        source=source,
        source_ref=item.source_ref,
        origin_id=item.origin_id,
        destination_id=item.destination_id,
        cargo_type=item.cargo_type,
        weight_tons=item.weight_tons,
        volume_m3=item.volume_m3,
        truck_type=item.truck_type,
        price_amount=item.price_amount,
        price_currency=item.price_currency,
        price_negotiable=item.price_negotiable,
        pickup_date=item.pickup_date,
        posted_at=item.posted_at,
        expires_at=item.expires_at,
        status=LoadStatus.ACTIVE if item.expires_at > now else LoadStatus.EXPIRED,
        parse_confidence=item.parse_confidence,
        fingerprint=item.fingerprint,
    )


def expire_loads(now: datetime | None = None) -> list[uuid.UUID]:
    """Mark active loads whose time has run out as expired; return their public ids."""
    now = now or timezone.now()
    table = Load._meta.db_table
    with connection.cursor() as cursor:
        cursor.execute(
            f"UPDATE {table} SET status = %s WHERE status = %s AND expires_at <= %s "  # noqa: S608
            "RETURNING public_id",
            [LoadStatus.EXPIRED, LoadStatus.ACTIVE, now],
        )
        return [row[0] for row in cursor.fetchall()]
