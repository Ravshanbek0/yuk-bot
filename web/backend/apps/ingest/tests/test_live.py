"""The demo kept alive: one load every 10-25 s, expiry, pruning, and a bounded total."""

import logging
from datetime import timedelta
from typing import Any, cast

import pytest
import redis
from celery import current_app
from django.conf import settings
from django.core.cache import cache
from django.test import override_settings
from django.utils import timezone

from apps.ingest import live, tasks
from apps.ingest.live import _SLOT_KEY
from apps.loads.models import Load
from apps.loads.tests.factories import make_load
from apps.loads.tests.helpers import read_log

pytestmark = pytest.mark.usefixtures("locations", "event_log")


def kinds(event_log: redis.Redis) -> list[str]:
    return [kind for kind, _data in read_log(event_log)]


# --- releasing ----------------------------------------------------------------------------


def test_a_release_makes_one_active_demo_load_that_lives_between_one_and_six_hours(
    django_capture_on_commit_callbacks: Any, event_log: redis.Redis
) -> None:
    now = timezone.now()

    with django_capture_on_commit_callbacks(execute=True):
        report = live.release_demo_load(now)

    assert report is not None
    assert report.created == 1
    load = Load.objects.get()
    assert (load.source, load.status) == ("demo", "active")
    assert timedelta(hours=1) <= load.expires_at - load.posted_at <= timedelta(hours=6)
    assert load.expires_at > now
    assert kinds(event_log) == ["load.created"]  # announced, after the commit


def test_only_one_release_per_window_however_many_workers_ask() -> None:
    now = timezone.now()

    first = live.release_demo_load(now)
    again = [live.release_demo_load(now + timedelta(seconds=i)) for i in range(1, 6)]

    assert first is not None
    assert again == [None] * 5
    assert Load.objects.count() == 1


def test_the_window_is_a_random_ten_to_twenty_five_seconds(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    timeouts = []
    original = cache.add

    def spy(key: str, value: Any, timeout: int) -> bool:
        timeouts.append(timeout)
        return original(key, value, timeout=timeout)

    monkeypatch.setattr(cache, "add", spy)

    for _ in range(40):
        cache.delete(_SLOT_KEY)
        live._slot_is_open()

    assert min(timeouts) >= settings.DEMO_DRIP_MIN_SECONDS == 10
    assert max(timeouts) <= settings.DEMO_DRIP_MAX_SECONDS == 25
    assert len(set(timeouts)) > 5  # it varies; it is not one fixed interval


def test_once_the_window_has_passed_the_next_load_is_released() -> None:
    now = timezone.now()
    assert live.release_demo_load(now) is not None

    cache.delete(_SLOT_KEY)  # what the passing of 10-25 s does
    second = live.release_demo_load(now + timedelta(seconds=30))

    assert second is not None
    assert Load.objects.count() == 2


@override_settings(DEMO_ACTIVE_LIMIT=2)
def test_nothing_is_released_while_the_active_limit_is_reached(
    caplog: pytest.LogCaptureFixture,
) -> None:
    make_load(1)
    make_load(2, origin="fergana", destination="bukhara")
    caplog.set_level(logging.WARNING)

    assert live.release_demo_load() is None

    assert Load.objects.count() == 2
    assert "limit reached" in caplog.text
    # the refused attempt did not use up the window
    assert cache.get(_SLOT_KEY) is None


@override_settings(DEMO_ACTIVE_LIMIT=5)
def test_the_total_stays_bounded_however_long_it_runs() -> None:
    start = timezone.now()

    for i in range(40):  # 40 windows' worth of releases
        cache.delete(_SLOT_KEY)
        live.release_demo_load(start + timedelta(seconds=30 * i))

    assert Load.objects.filter(status="active").count() == 5


def test_a_load_that_expired_does_not_count_against_the_limit() -> None:
    now = timezone.now()
    with override_settings(DEMO_ACTIVE_LIMIT=1):
        make_load(
            "gone",
            status="expired",
            posted_at=now - timedelta(hours=9),
            expires_at=now - timedelta(hours=1),
        )

        assert live.release_demo_load(now) is not None


def test_the_same_instant_always_makes_the_same_load_and_different_instants_differ() -> None:
    now = timezone.now()
    generator = live._generator()

    a = generator.live_load(now, timedelta(hours=2))
    b = generator.live_load(now, timedelta(hours=2))
    c = generator.live_load(now + timedelta(seconds=1), timedelta(hours=2))

    assert a == b
    assert a.source_ref != c.source_ref
    assert a.expires_at == a.posted_at + timedelta(hours=2)


# --- expiring -----------------------------------------------------------------------------


def test_loads_past_their_time_expire_and_the_stream_is_told(event_log: redis.Redis) -> None:
    now = timezone.now()
    due = make_load(
        "due", posted_at=now - timedelta(hours=3), expires_at=now - timedelta(minutes=1)
    )
    later = make_load("later")

    count = live.expire_due(now)

    assert count == 1
    due.refresh_from_db()
    later.refresh_from_db()
    assert (due.status, later.status) == ("expired", "active")
    assert read_log(event_log) == [("load.expired", {"public_ids": [str(due.public_id)]})]


def test_a_sweep_with_nothing_to_expire_is_silent(event_log: redis.Redis) -> None:
    make_load("fine")

    assert live.expire_due() == 0
    assert kinds(event_log) == []


def test_a_load_is_expired_once_not_every_sweep(event_log: redis.Redis) -> None:
    now = timezone.now()
    make_load("due", posted_at=now - timedelta(hours=3), expires_at=now - timedelta(minutes=1))

    assert live.expire_due(now) == 1
    assert live.expire_due(now + timedelta(seconds=10)) == 0
    assert kinds(event_log) == ["load.expired"]


# --- pruning ------------------------------------------------------------------------------


def test_demo_loads_older_than_the_history_window_are_deleted_and_recent_ones_kept() -> None:
    now = timezone.now()
    old = now - timedelta(days=settings.DEMO_HISTORY_DAYS + 1)
    make_load("old", status="expired", posted_at=old, expires_at=old + timedelta(hours=5))
    recent = now - timedelta(days=settings.DEMO_HISTORY_DAYS - 1)
    kept = make_load(
        "recent", status="expired", posted_at=recent, expires_at=recent + timedelta(hours=5)
    )

    assert live.prune_demo(now) == 1

    assert list(Load.objects.all()) == [kept]


# --- the schedule -------------------------------------------------------------------------


def test_every_scheduled_job_is_a_registered_task_and_drops_ticks_nobody_picked_up() -> None:
    current_app.loader.import_default_modules()
    schedule = settings.CELERY_BEAT_SCHEDULE

    assert set(schedule) == {"expire-due-loads", "demo-drip", "demo-prune"}
    for name, entry in schedule.items():
        assert entry["task"] in current_app.tasks, name
        # a tick that waits longer than this is stale: a worker back after an outage must
        # not replay an hour of one-second ticks
        assert cast(dict[str, Any], entry["options"])["expires"] > 0, name
    assert schedule["demo-drip"]["schedule"] == 1.0


def test_the_tasks_run_the_jobs(event_log: redis.Redis) -> None:
    now = timezone.now()
    make_load("due", posted_at=now - timedelta(hours=3), expires_at=now - timedelta(minutes=1))

    tasks.expire_due.delay()
    tasks.demo_prune.delay()
    tasks.demo_drip.delay()

    assert Load.objects.filter(status="expired").count() == 1
    assert Load.objects.filter(status="active").count() == 1  # the drip released one
