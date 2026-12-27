"""The demo's clock without a worker: it runs only while someone is watching.

A free web host has no background worker and sends the site to sleep when nobody visits, and a
database that is queried every second never sleeps (and uses up its free hours). So with
DEMO_CLOCK=inprocess the jobs that Celery beat runs elsewhere (apps/ingest/live.py) run inside
the web process instead:

* While at least one live stream is open, a task ticks once a second: a new load is released
  when one is due, expired loads are closed every 10 s, old ones pruned once an hour. A minute
  after the last viewer leaves, the task ends and the database is left alone.
* While nobody watches, time for the demo stands still. When the next visitor arrives, the
  loads that were active when the clock stopped are moved forward by the length of the pause
  (`catch_up`), so the site opens as full as it was left instead of with every load expired.
  Only synthetic, active loads move; history is untouched.

This is a demo-only device and the UI already says the data is a demo. The real source does not
use it: nothing here applies to data that did not come from the generator.
"""

import asyncio
import logging
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

from django.conf import settings
from django.core.cache import cache as shared_cache
from django.db import connection, connections, transaction
from django.db.models import DateField, ExpressionWrapper, F, Max
from django.utils import timezone

from apps.ingest import live
from apps.loads.events import announce_resync
from apps.loads.models import DataSource, Load, LoadStatus

logger = logging.getLogger(__name__)

# Any number will do, as long as every process uses the same one.
_ADVISORY_LOCK = 7_426_001
_PRUNE_SLOT_KEY = "demo:prune-slot"
_EXPIRE_EVERY_SECONDS = 10

_task: asyncio.Task[None] | None = None


def idle_for(now: datetime) -> timedelta:
    """How long ago the newest demo load was posted (zero when there is none)."""
    newest = Load.objects.filter(source=DataSource.DEMO).aggregate(newest=Max("posted_at"))[
        "newest"
    ]
    return timedelta(0) if newest is None else max(now - newest, timedelta(0))


def catch_up(now: datetime | None = None) -> timedelta:
    """Move the active demo loads forward over a pause. Returns how far they were moved.

    While the clock ran, a new load arrived every 10-25 s, so the newest one is never older
    than that. If it is older than DEMO_STALE_AFTER_SECONDS, the clock was stopped for the
    difference, and nothing expired during the pause because nothing was running.
    """
    now = now or timezone.now()
    limit = timedelta(seconds=settings.DEMO_STALE_AFTER_SECONDS)
    if idle_for(now) <= limit:  # the usual case: one cheap query, no lock
        return timedelta(0)

    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_advisory_xact_lock(%s)", [_ADVISORY_LOCK])
        # Another process may have done this while this one waited for the lock.
        gap = idle_for(now)
        if gap <= limit:
            return timedelta(0)
        shifted: dict[str, object] = {
            "posted_at": F("posted_at") + gap,
            "expires_at": F("expires_at") + gap,
        }
        if gap.days:
            shifted["pickup_date"] = ExpressionWrapper(
                F("pickup_date") + timedelta(days=gap.days), output_field=DateField()
            )
        moved = Load.objects.filter(source=DataSource.DEMO, status=LoadStatus.ACTIVE).update(
            **shifted
        )
        if moved:
            # Open pages hold the old times: tell them to reload, after the commit.
            transaction.on_commit(lambda: announce_resync("the demo clock resumed"))
    logger.info("demo clock resumed after %s: %d active loads moved", gap, moved)
    return gap if moved else timedelta(0)


def ensure_running(viewers: Callable[[], int]) -> None:
    """Start the clock unless it is running. Call from async code when a viewer connects.

    `viewers` says how many streams are open; the clock ends when it has said zero for
    DEMO_CLOCK_GRACE_SECONDS.
    """
    global _task
    if settings.DEMO_CLOCK != "inprocess":
        return
    if _task is None or _task.done():
        _task = asyncio.get_running_loop().create_task(_run(viewers))


def is_running() -> bool:
    return _task is not None and not _task.done()


async def _run(viewers: Callable[[], int]) -> None:
    loop = asyncio.get_running_loop()
    # One thread of its own: the database connection belongs to the thread, so the clock keeps
    # a single connection while it runs instead of opening one every second (over the network,
    # with TLS, that would be most of the work), and can close it when it stops.
    worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="demo-clock")
    idle_since: float | None = None
    seconds = 0
    logger.info("demo clock started")
    try:
        while True:
            await loop.run_in_executor(worker, _step, seconds)
            await asyncio.sleep(1)
            seconds += 1
            if viewers() > 0:
                idle_since = None
                continue
            idle_since = loop.time() if idle_since is None else idle_since
            if loop.time() - idle_since >= settings.DEMO_CLOCK_GRACE_SECONDS:
                return
    finally:
        # The database may suspend now: leave no connection open to it.
        await loop.run_in_executor(worker, _drop_connections)
        worker.shutdown(wait=False)
        logger.info("demo clock stopped after %d s", seconds)


def _drop_connections() -> None:
    connections.close_all()


def _step(seconds: int) -> None:
    """One tick, in the clock's own thread. Never raises: a hiccup in the database (a suspended
    one wakes slowly) must not end the clock. After one, the connection is dropped so the next
    tick starts from a fresh one."""
    try:
        if seconds % _EXPIRE_EVERY_SECONDS == 0:
            catch_up()
            live.expire_due()
            if shared_cache.add(_PRUNE_SLOT_KEY, 1, timeout=3600):
                live.prune_demo()
        live.release_demo_load()
    except Exception:
        logger.exception("demo clock tick failed")
        _drop_connections()
