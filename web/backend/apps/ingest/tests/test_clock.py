"""The demo clock that needs no worker: catching up after a pause, and ticking while watched."""

import asyncio
import threading
from datetime import date, timedelta
from typing import Any

import pytest
import redis
from django.db import connection
from django.test import RequestFactory, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from apps.ingest import clock, live, middleware
from apps.loads.models import Load
from apps.loads.tests.factories import make_load
from apps.loads.tests.helpers import read_log

pytestmark = pytest.mark.usefixtures("locations", "event_log")

PAUSE = timedelta(hours=30)


@pytest.fixture(autouse=True)
def _keep_the_test_connection(monkeypatch: pytest.MonkeyPatch) -> None:
    """The clock and the middleware close connections; in a test that would close the one
    connection the test's own transaction lives on."""
    monkeypatch.setattr(clock, "_drop_connections", lambda: None)
    monkeypatch.setattr(middleware, "close_old_connections", lambda: None)


def kinds(event_log: redis.Redis) -> list[str]:
    return [kind for kind, _data in read_log(event_log)]


def a_site_left_idle(now: Any) -> None:
    """The state a pause leaves: the newest load is 30 h old, and loads that were still
    active when the clock stopped have run past their time (nothing expired them)."""
    make_load(
        "newest",
        posted_at=now - PAUSE,
        expires_at=now - PAUSE + timedelta(hours=3),
        pickup_date=(now - PAUSE).date(),
    )
    make_load(
        "older",
        posted_at=now - PAUSE - timedelta(hours=2),
        expires_at=now - PAUSE + timedelta(hours=1),
        pickup_date=(now - PAUSE).date() + timedelta(days=1),
    )
    make_load(
        "closed",
        status="expired",
        posted_at=now - timedelta(days=5),
        expires_at=now - timedelta(days=4),
    )


# --- catching up --------------------------------------------------------------------------


def test_after_a_pause_the_active_loads_are_moved_forward_by_its_length(
    django_capture_on_commit_callbacks: Any, event_log: redis.Redis
) -> None:
    now = timezone.now()
    a_site_left_idle(now)
    before = {load.source_ref: load for load in Load.objects.all()}

    with django_capture_on_commit_callbacks(execute=True):
        moved_by = clock.catch_up(now)

    assert moved_by == PAUSE
    after = {load.source_ref: load for load in Load.objects.all()}
    active = [ref for ref, load in before.items() if load.status == "active"]
    assert len(active) == 2
    for ref in active:
        assert after[ref].posted_at == before[ref].posted_at + PAUSE
        assert after[ref].expires_at == before[ref].expires_at + PAUSE
        assert after[ref].expires_at > now  # they are alive again
        assert after[ref].expires_at - after[ref].posted_at == (
            before[ref].expires_at - before[ref].posted_at
        )
    assert kinds(event_log) == ["stream.resync"]  # open pages are told to reload


def test_pickup_dates_move_by_whole_days_and_stay_a_date() -> None:
    now = timezone.now()
    a_site_left_idle(now)
    newest_pickup = (now - PAUSE).date()

    clock.catch_up(now)

    load = Load.objects.get(source_ref=make_ref("newest"))
    assert isinstance(load.pickup_date, date)
    assert load.pickup_date == newest_pickup + timedelta(days=1)  # 30 h is one whole day


def make_ref(label: str) -> str:
    from apps.loads.tests.factories import ref

    return ref(label)


def test_loads_that_were_already_closed_are_left_where_they_are() -> None:
    now = timezone.now()
    a_site_left_idle(now)
    closed = Load.objects.get(status="expired")

    clock.catch_up(now)

    again = Load.objects.get(pk=closed.pk)
    assert (again.posted_at, again.expires_at) == (closed.posted_at, closed.expires_at)


def test_nothing_moves_while_the_clock_has_been_running() -> None:
    now = timezone.now()
    make_load("fresh", posted_at=now - timedelta(seconds=20), expires_at=now + timedelta(hours=3))

    assert clock.catch_up(now) == timedelta(0)

    load = Load.objects.get()
    assert load.posted_at == now - timedelta(seconds=20)


def test_a_second_catch_up_right_after_the_first_moves_nothing(
    django_capture_on_commit_callbacks: Any,
) -> None:
    now = timezone.now()
    a_site_left_idle(now)

    with django_capture_on_commit_callbacks(execute=True):
        first = clock.catch_up(now)
        second = clock.catch_up(now)

    assert first == PAUSE
    assert second == timedelta(0)  # the newest load is now current


def test_an_empty_database_has_nothing_to_catch_up() -> None:
    assert clock.catch_up() == timedelta(0)


def test_catching_up_takes_the_advisory_lock_so_two_processes_cannot_both_move_the_loads() -> None:
    now = timezone.now()
    a_site_left_idle(now)

    with CaptureQueriesContext(connection) as queries:
        clock.catch_up(now)

    statements = [query["sql"] for query in queries.captured_queries]
    lock = next(i for i, sql in enumerate(statements) if "pg_advisory_xact_lock" in sql)
    update = next(i for i, sql in enumerate(statements) if sql.startswith('UPDATE "loads_load"'))
    assert lock < update  # the gap is measured again, and the loads moved, only under the lock


# --- the first request after a pause ------------------------------------------------------


@override_settings(DEMO_CLOCK="inprocess")
def test_the_middleware_catches_up_before_the_first_data_request_is_answered(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    now = timezone.now()
    a_site_left_idle(now)
    monkeypatch.setattr(middleware, "_last_check", float("-inf"))
    seen: list[int] = []

    def view(request: Any) -> Any:
        seen.append(Load.objects.filter(status="active", expires_at__gt=timezone.now()).count())
        return object()

    handler = middleware.DemoCatchUpMiddleware(view)
    handler(RequestFactory().get("/api/v1/loads"))

    assert seen == [2]  # both active loads were alive again when the view ran


@override_settings(DEMO_CLOCK="inprocess")
def test_the_middleware_checks_at_most_once_in_a_few_seconds_and_ignores_other_paths(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[int] = []

    def counted() -> timedelta:
        calls.append(1)
        return timedelta(0)

    monkeypatch.setattr(clock, "catch_up", counted)
    monkeypatch.setattr(middleware, "_last_check", float("-inf"))
    handler = middleware.DemoCatchUpMiddleware(lambda request: object())

    handler(RequestFactory().get("/api/v1/health"))  # must not wake the database
    assert calls == []
    handler(RequestFactory().get("/api/v1/loads"))
    handler(RequestFactory().get("/api/v1/stats/overview"))
    handler(RequestFactory().get("/api/v1/loads/map"))

    assert calls == [1]


def test_the_middleware_is_switched_off_unless_the_clock_runs_in_process() -> None:
    from django.core.exceptions import MiddlewareNotUsed

    with pytest.raises(MiddlewareNotUsed):
        middleware.DemoCatchUpMiddleware(lambda request: object())  # DEMO_CLOCK is "celery"


@override_settings(DEMO_CLOCK="inprocess")
def test_a_failing_catch_up_does_not_fail_the_request(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def broken() -> timedelta:
        raise RuntimeError("database is waking up")

    monkeypatch.setattr(clock, "catch_up", broken)
    monkeypatch.setattr(middleware, "_last_check", float("-inf"))
    marker = object()

    result = middleware.DemoCatchUpMiddleware(lambda request: marker)(
        RequestFactory().get("/api/v1/loads")
    )

    assert result is marker
    assert "catch-up failed" in caplog.text


# --- the ticking --------------------------------------------------------------------------


def test_a_tick_every_tenth_second_expires_due_loads_and_each_tick_may_release_one(
    event_log: redis.Redis, django_capture_on_commit_callbacks: Any
) -> None:
    now = timezone.now()
    make_load("due", posted_at=now - timedelta(hours=3), expires_at=now - timedelta(minutes=1))
    # A load from a few seconds ago: the clock has been running, so nothing is caught up.
    make_load("recent", posted_at=now - timedelta(seconds=5), expires_at=now + timedelta(hours=2))

    with django_capture_on_commit_callbacks(execute=True):
        clock._step(0)

    assert Load.objects.get(source_ref=make_ref("due")).status == "expired"
    assert Load.objects.filter(status="active").count() == 2  # "recent" and the one released
    assert kinds(event_log).count("load.created") == 1
    assert kinds(event_log).count("load.expired") == 1


def test_a_failing_tick_is_logged_does_not_raise_and_drops_the_connection(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def broken() -> int:
        raise RuntimeError("connection reset")

    dropped: list[bool] = []
    monkeypatch.setattr(live, "expire_due", broken)
    monkeypatch.setattr(clock, "_drop_connections", lambda: dropped.append(True))

    clock._step(0)

    assert "demo clock tick failed" in caplog.text
    assert dropped == [True]  # the next tick starts from a fresh connection


def test_the_clock_does_not_start_when_celery_keeps_the_demo_alive() -> None:
    async def start() -> bool:
        clock.ensure_running(lambda: 1)
        return clock.is_running()

    assert asyncio.run(start()) is False  # DEMO_CLOCK defaults to "celery"


@override_settings(DEMO_CLOCK="inprocess", DEMO_CLOCK_GRACE_SECONDS=0)
def test_the_clock_ticks_while_someone_watches_and_stops_when_they_leave(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    steps: list[int] = []
    monkeypatch.setattr(clock, "_step", steps.append)
    sleeps: list[float] = []
    real_sleep = asyncio.sleep

    async def quick(delay: float) -> None:
        sleeps.append(delay)
        await real_sleep(0)

    monkeypatch.setattr(asyncio, "sleep", quick)
    viewers = iter([2, 2, 1, 0, 0, 0, 0])  # three ticks with viewers, then everyone leaves

    async def scenario() -> tuple[bool, bool]:
        clock.ensure_running(lambda: next(viewers))
        clock.ensure_running(lambda: 99)  # a second viewer must not start a second clock
        running = clock.is_running()
        assert clock._task is not None
        await clock._task
        return running, clock.is_running()

    running_at_first, running_at_end = asyncio.run(scenario())

    assert running_at_first is True
    assert running_at_end is False
    # Ticks are numbered from 0. The viewer count is read after each one: 2, 2, 1, then 0 ends it.
    assert steps == [0, 1, 2, 3]
    assert set(sleeps) == {1}


@override_settings(DEMO_CLOCK="inprocess", DEMO_CLOCK_GRACE_SECONDS=0)
def test_a_new_viewer_after_the_clock_stopped_starts_it_again(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    steps: list[int] = []
    monkeypatch.setattr(clock, "_step", steps.append)
    real_sleep = asyncio.sleep
    monkeypatch.setattr(asyncio, "sleep", lambda delay: real_sleep(0))

    async def scenario() -> None:
        for _ in range(2):
            clock.ensure_running(lambda: 0)
            assert clock._task is not None
            await clock._task

    asyncio.run(scenario())

    assert steps == [0, 0]  # each start begins with a tick of its own, numbered from 0


@override_settings(DEMO_CLOCK="inprocess", DEMO_CLOCK_GRACE_SECONDS=0)
def test_every_tick_runs_in_one_thread_of_its_own_and_its_connection_is_closed_at_the_end(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ticked_in: list[int] = []
    dropped_in: list[int] = []
    monkeypatch.setattr(clock, "_step", lambda seconds: ticked_in.append(threading.get_ident()))
    monkeypatch.setattr(
        clock, "_drop_connections", lambda: dropped_in.append(threading.get_ident())
    )
    real_sleep = asyncio.sleep
    monkeypatch.setattr(asyncio, "sleep", lambda delay: real_sleep(0))
    viewers = iter([1, 1, 0, 0])

    async def scenario() -> None:
        clock.ensure_running(lambda: next(viewers))
        assert clock._task is not None
        await clock._task

    asyncio.run(scenario())

    assert len(ticked_in) == 3
    assert len(set(ticked_in)) == 1  # one thread, so one connection for the whole run
    assert ticked_in[0] != threading.get_ident()  # not the event loop's own thread
    assert dropped_in == [ticked_in[0]]  # closed in the thread that owns it
