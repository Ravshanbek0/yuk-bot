"""Publishing to the event log: only after commit, never fatal, privacy-safe."""

import logging
import uuid
from datetime import timedelta
from typing import Any

import pytest
import redis
from django.conf import settings
from django.test import Client

from apps.ingest.services import ingest
from apps.ingest.tests.factories import NOW, make_record
from apps.loads import events
from apps.loads.events import (
    EXPIRED_PER_EVENT,
    LOAD_CREATED,
    LOAD_EXPIRED,
    STREAM_RESYNC,
    announce_created,
    announce_expired,
    announce_resync,
    publish,
)
from apps.loads.models import Load
from apps.loads.tests.helpers import read_log as entries

pytestmark = pytest.mark.usefixtures("locations", "event_log")


# --- after commit -------------------------------------------------------------------------


def test_a_new_load_is_announced_only_once_its_transaction_has_committed(
    django_capture_on_commit_callbacks: Any, event_log: redis.Redis
) -> None:
    with django_capture_on_commit_callbacks(execute=False) as callbacks:
        report = ingest([make_record("a")], source="demo", now=NOW, on_created=announce_created)

    assert report.created == 1
    # the load is written but not committed: nobody may be told about it yet
    assert event_log.xlen(settings.EVENT_STREAM_KEY) == 0
    assert len(callbacks) == 1

    callbacks[0]()  # what the database does at COMMIT

    [(kind, data)] = entries(event_log)
    assert kind == LOAD_CREATED
    assert data["public_id"] == str(Load.objects.get().public_id)


def test_the_event_is_the_same_object_the_list_endpoint_returns(
    django_capture_on_commit_callbacks: Any, event_log: redis.Redis
) -> None:
    with django_capture_on_commit_callbacks(execute=True):
        ingest([make_record("a")], source="demo", now=NOW, on_created=announce_created)

    [(_, event)] = entries(event_log)
    listed = Client().get("/api/v1/loads", {"status": "all"}).json()["results"]

    assert listed == [event]


def test_nothing_is_announced_for_a_record_that_was_rejected_or_already_known(
    django_capture_on_commit_callbacks: Any, event_log: redis.Redis
) -> None:
    ingest([make_record("a")], source="demo", now=NOW)  # first time, no announcer
    with django_capture_on_commit_callbacks(execute=True):
        ingest(
            [
                make_record("a"),  # already ingested
                make_record("b", origin="Nowhere-ville"),  # unknown place: rejected
            ],
            source="demo",
            now=NOW,
            on_created=announce_created,
        )

    assert event_log.xlen(settings.EVENT_STREAM_KEY) == 0


def test_a_batch_is_announced_oldest_first_so_ids_follow_posting_order(
    django_capture_on_commit_callbacks: Any, event_log: redis.Redis
) -> None:
    records = [
        make_record(1, posted_at=NOW - timedelta(hours=1), weight_tons=11),
        make_record(2, posted_at=NOW - timedelta(hours=3), weight_tons=12),
        make_record(3, posted_at=NOW - timedelta(hours=2), weight_tons=13),
    ]
    with django_capture_on_commit_callbacks(execute=True):
        ingest(records, source="demo", now=NOW, on_created=announce_created)

    weights = [data["weight_tons"] for _, data in entries(event_log)]
    assert weights == ["12.00", "13.00", "11.00"]


# --- expiry and resync --------------------------------------------------------------------


def test_expired_ids_travel_in_groups_so_a_big_sweep_is_a_few_events(
    event_log: redis.Redis,
) -> None:
    ids = [uuid.uuid4() for _ in range(EXPIRED_PER_EVENT * 2 + 50)]

    announce_expired(ids)

    sent = entries(event_log)
    assert [kind for kind, _ in sent] == [LOAD_EXPIRED] * 3
    assert [len(data["public_ids"]) for _, data in sent] == [100, 100, 50]
    assert sorted(i for _, data in sent for i in data["public_ids"]) == sorted(map(str, ids))


def test_announcing_nothing_publishes_nothing(event_log: redis.Redis) -> None:
    announce_expired([])

    assert event_log.xlen(settings.EVENT_STREAM_KEY) == 0


def test_a_resync_names_its_reason(event_log: redis.Redis) -> None:
    announce_resync("demo data rebuilt")

    assert entries(event_log) == [(STREAM_RESYNC, {"reason": "demo data rebuilt"})]


# --- the log itself -----------------------------------------------------------------------


def test_the_log_is_capped_so_it_cannot_grow_without_end(
    event_log: redis.Redis, settings: Any
) -> None:
    settings.EVENT_STREAM_MAXLEN = 100  # approximate trimming works in blocks of ~100

    for n in range(1000):
        publish(LOAD_CREATED, {"n": n})

    length = event_log.xlen(settings.EVENT_STREAM_KEY)
    assert length < 300  # not 1000: old events were dropped as new ones came
    assert entries(event_log)[-1][1] == {"n": 999}


def test_if_redis_is_down_publishing_fails_quietly_because_the_data_is_already_safe(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    class Broken:
        def xadd(self, *args: Any, **kwargs: Any) -> str:
            raise redis.ConnectionError("down")

    monkeypatch.setattr(events, "_client", lambda url: Broken())
    caplog.set_level(logging.WARNING)

    result = publish(LOAD_CREATED, {"a": 1})

    assert result is None
    assert "not published: Redis unavailable" in caplog.text


def test_an_ingest_still_succeeds_when_the_announcement_cannot_be_sent(
    monkeypatch: pytest.MonkeyPatch, django_capture_on_commit_callbacks: Any
) -> None:
    class Broken:
        def xadd(self, *args: Any, **kwargs: Any) -> str:
            raise redis.ConnectionError("down")

    monkeypatch.setattr(events, "_client", lambda url: Broken())

    with django_capture_on_commit_callbacks(execute=True):
        report = ingest([make_record("a")], source="demo", now=NOW, on_created=announce_created)

    assert report.created == 1
    assert Load.objects.count() == 1
