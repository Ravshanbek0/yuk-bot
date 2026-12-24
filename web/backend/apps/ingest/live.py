"""The demo kept alive: new loads arrive, old ones expire, the total stays bounded.

These are the three jobs behind the Celery beat schedule (see apps/ingest/tasks.py). They
are plain functions so they can be tested without Celery.

* `release_demo_load`: one new synthetic load every DEMO_DRIP_MIN..MAX seconds, made by the
  same generator as the history and sent through the same ingestion (privacy filter,
  de-duplication, events after commit). Nothing downstream can tell it from any other load.
* `expire_due`: loads past `expires_at` become expired, and the stream is told.
* `prune_demo`: demo loads older than DEMO_HISTORY_DAYS are deleted, so the table does not
  grow for ever.

How the total stays bounded: a released load lives 1 to 6 hours, so with one release per
17.5 s on average the active count settles near 720 (rate x mean lifetime). As a backstop,
nothing is released while DEMO_ACTIVE_LIMIT loads are already active.
"""

import logging
import random
from datetime import datetime, timedelta
from functools import cache

from django.conf import settings
from django.core.cache import cache as shared_cache
from django.utils import timezone

from apps.ingest.services import IngestReport, expire_loads, ingest
from apps.ingest.sources.demo.generator import DemoConfig, DemoGenerator
from apps.loads.events import announce_created, announce_expired
from apps.loads.models import DataSource, Load, LoadStatus

logger = logging.getLogger(__name__)

# A release can be folded into an existing load as a repost (same route, cargo, weight and
# truck within 48 h). Then nothing new appears, so draw again, a few times at most.
_ATTEMPTS = 5
_SLOT_KEY = "demo:release-slot"


@cache
def _generator() -> DemoGenerator:
    # Building the route table is the slow part and does not depend on time: do it once.
    return DemoGenerator(DemoConfig(), timezone.now())


def release_demo_load(now: datetime | None = None) -> IngestReport | None:
    """Release one load if one is due. Returns None when it is not time yet or not allowed."""
    now = now or timezone.now()
    if _active_count(now) >= settings.DEMO_ACTIVE_LIMIT:
        logger.warning(
            "Demo release skipped: %d active loads (limit reached)", settings.DEMO_ACTIVE_LIMIT
        )
        return None
    if not _slot_is_open():
        return None

    low, high = settings.DEMO_DRIP_LIFETIME_HOURS
    report = IngestReport()
    for attempt in range(_ATTEMPTS):
        # A different instant per attempt gives a different load each time.
        moment = now - timedelta(microseconds=attempt)
        lifetime = timedelta(hours=random.uniform(low, high))  # noqa: S311
        record = _generator().live_load(moment, lifetime)
        report = ingest([record], source=DataSource.DEMO, now=now, on_created=announce_created)
        if report.created:
            break
    return report


def _slot_is_open() -> bool:
    """True once per random 10-25 s window, however many workers ask.

    `add` stores the key only if it is absent, atomically, and the key expires by itself.
    So exactly one caller per window gets True, and the window length is the random gap.
    """
    gap = random.randint(settings.DEMO_DRIP_MIN_SECONDS, settings.DEMO_DRIP_MAX_SECONDS)  # noqa: S311
    return bool(shared_cache.add(_SLOT_KEY, 1, timeout=gap))


def _active_count(now: datetime) -> int:
    return Load.objects.filter(status=LoadStatus.ACTIVE, expires_at__gt=now).count()


def expire_due(now: datetime | None = None) -> int:
    """Expire loads whose time has run out and announce it. Returns how many."""
    expired = expire_loads(now)
    if expired:
        announce_expired(expired)
        logger.info("expired %d loads", len(expired))
    return len(expired)


def prune_demo(now: datetime | None = None) -> int:
    """Delete demo loads older than DEMO_HISTORY_DAYS. Returns how many were deleted."""
    now = now or timezone.now()
    cutoff = now - timedelta(days=settings.DEMO_HISTORY_DAYS)
    deleted, _ = Load.objects.filter(source=DataSource.DEMO, posted_at__lt=cutoff).delete()
    if deleted:
        logger.info("pruned %d demo loads older than %d days", deleted, settings.DEMO_HISTORY_DAYS)
    return deleted
