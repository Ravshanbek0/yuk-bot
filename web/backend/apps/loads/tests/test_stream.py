"""The live stream: SSE framing, resuming after a disconnect, and the endpoint around it.

The generator is driven directly with `asyncio.run`, against the real Redis (database 15),
so what is tested is the code that runs in production, not a stand-in for it.
"""

import asyncio
import json
import logging
from collections.abc import AsyncIterator, Awaitable
from typing import Any

import pytest
import redis
from django.conf import settings
from django.test import AsyncClient, Client, override_settings

from apps.loads.events import LOAD_CREATED, LOAD_EXPIRED, STREAM_RESYNC, publish
from apps.loads.stream import (
    HEARTBEAT,
    event_stream,
    format_event,
    open_streams,
    parse_event_id,
)

RETRY = "retry: 3000\n\n"


def parse(chunk: str) -> dict[str, Any]:
    """One SSE message as a dict: id (or None), event, data (decoded JSON)."""
    fields: dict[str, Any] = {"id": None}
    for line in chunk.strip("\n").split("\n"):
        name, _, value = line.partition(": ")
        fields[name] = value
    fields["data"] = json.loads(fields["data"])
    return fields


def run(coroutine: Awaitable[Any]) -> Any:
    return asyncio.run(asyncio.wait_for(coroutine, timeout=20))


async def take(stream: AsyncIterator[str], count: int) -> list[str]:
    """The next `count` chunks, then close the stream the way a dropped client would."""
    chunks = []
    try:
        for _ in range(count):
            chunks.append(await asyncio.wait_for(anext(stream), timeout=5))
    finally:
        await stream.aclose()  # type: ignore[attr-defined]
    return chunks


def three_events() -> list[str]:
    ids = [publish(LOAD_CREATED, {"n": n}) for n in (1, 2, 3)]
    assert all(ids)
    return [str(entry_id) for entry_id in ids]


pytestmark = pytest.mark.usefixtures("event_log")

# --- framing ------------------------------------------------------------------------------


def test_an_event_is_id_then_event_then_one_line_of_data() -> None:
    assert format_event("load.created", '{"a":1}', "17-0") == (
        'id: 17-0\nevent: load.created\ndata: {"a":1}\n\n'
    )


def test_a_heartbeat_has_no_id_so_it_never_moves_the_resume_position() -> None:
    assert format_event("heartbeat", "{}") == "event: heartbeat\ndata: {}\n\n"


def test_event_ids_compare_as_numbers_not_as_text() -> None:
    assert parse_event_id("9-0") < parse_event_id("10-0")
    assert parse_event_id("5-2") > parse_event_id("5-1")


# --- following the stream -----------------------------------------------------------------


def test_a_quiet_stream_sends_heartbeats_and_ends_by_itself_after_the_time_limit() -> None:
    async def scenario() -> list[str]:
        return [chunk async for chunk in event_stream(None)]

    chunks = run(scenario())

    assert chunks[0] == RETRY
    heartbeats = [parse(chunk) for chunk in chunks[1:]]
    assert len(heartbeats) >= 2  # test settings: heartbeat every 1 s, connection ends after 3 s
    assert all(beat["event"] == HEARTBEAT and beat["id"] is None for beat in heartbeats)
    assert open_streams() == 0


def test_an_event_published_while_connected_arrives_with_its_redis_id() -> None:
    async def scenario() -> tuple[str, list[str]]:
        stream = event_stream(None)
        assert await anext(stream) == RETRY
        waiting = asyncio.ensure_future(take(stream, 1))
        await asyncio.sleep(0.3)  # the stream is now waiting on Redis
        entry_id = publish(LOAD_CREATED, {"public_id": "abc"})
        assert entry_id is not None
        return entry_id, await waiting

    entry_id, chunks = run(scenario())

    message = parse(chunks[0])
    assert message["event"] == LOAD_CREATED
    assert message["id"] == entry_id
    assert message["data"] == {"public_id": "abc"}


def test_a_new_connection_does_not_replay_history() -> None:
    three_events()

    chunks = run(take(event_stream(None), 2))

    assert chunks[0] == RETRY
    assert parse(chunks[1])["event"] == HEARTBEAT  # not one of the three old events


# --- resuming -----------------------------------------------------------------------------


def test_reconnecting_with_last_event_id_replays_exactly_what_was_missed() -> None:
    first, second, third = three_events()

    chunks = run(take(event_stream(first), 3))

    assert chunks[0] == RETRY
    replayed = [parse(chunk) for chunk in chunks[1:]]
    assert [(m["id"], m["data"]) for m in replayed] == [(second, {"n": 2}), (third, {"n": 3})]


def test_reconnecting_when_nothing_was_missed_replays_nothing() -> None:
    *_, newest = three_events()

    chunks = run(take(event_stream(newest), 2))

    assert parse(chunks[1])["event"] == HEARTBEAT


def test_events_published_during_the_gap_and_after_are_both_delivered_in_order() -> None:
    first, *_ = three_events()

    async def scenario() -> list[str]:
        stream = event_stream(first)
        waiting = asyncio.ensure_future(take(stream, 4))
        await asyncio.sleep(0.3)
        publish(LOAD_EXPIRED, {"public_ids": ["x"]})
        return await waiting

    chunks = run(scenario())

    messages = [parse(chunk) for chunk in chunks[1:]]
    assert [m["data"] for m in messages] == [{"n": 2}, {"n": 3}, {"public_ids": ["x"]}]
    ids = [parse_event_id(m["id"]) for m in messages]
    assert ids == sorted(ids)


def test_a_position_older_than_the_log_is_answered_with_a_resync_not_silence() -> None:
    *_, newest = three_events()

    chunks = run(take(event_stream("1-0"), 2))

    resync = parse(chunks[1])
    assert resync["event"] == STREAM_RESYNC
    assert resync["data"] == {"reason": "history_unavailable"}
    assert resync["id"] == newest  # the client resumes from here on its next reconnect


def test_a_log_that_was_trimmed_past_the_clients_position_is_a_resync(
    event_log: redis.Redis,
) -> None:
    first, *_ = three_events()
    # exact trim (the default is approximate, which would keep all three): only the third is left
    event_log.xtrim(settings.EVENT_STREAM_KEY, maxlen=1, approximate=False)

    chunks = run(take(event_stream(first), 2))

    assert parse(chunks[1])["event"] == STREAM_RESYNC


def test_an_empty_log_cannot_vouch_for_a_position_so_it_is_a_resync() -> None:
    chunks = run(take(event_stream("1700000000000-0"), 2))

    assert parse(chunks[1])["event"] == STREAM_RESYNC


# --- housekeeping -------------------------------------------------------------------------


def test_the_open_stream_count_goes_up_while_connected_and_back_to_zero() -> None:
    async def scenario() -> tuple[int, int]:
        stream = event_stream(None)
        await anext(stream)
        during = open_streams()
        await stream.aclose()  # type: ignore[attr-defined]
        return during, open_streams()

    assert run(scenario()) == (1, 0)


@override_settings(REDIS_URL="redis://127.0.0.1:1/15")
def test_if_redis_goes_away_the_stream_ends_quietly_and_the_client_reconnects(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.WARNING)

    async def scenario() -> list[str]:
        return [chunk async for chunk in event_stream(None)]

    chunks = run(scenario())

    assert chunks == [RETRY]
    assert "Event stream ended: Redis unavailable" in caplog.text
    assert open_streams() == 0


# --- the endpoint -------------------------------------------------------------------------

URL = "/api/v1/loads/stream"


@pytest.mark.parametrize("bad", ["abc", "12", "12-", "-3", "1-2-3", "1;DROP", "x" * 50])
def test_a_malformed_last_event_id_is_a_400_whether_header_or_parameter(bad: str) -> None:
    by_header = Client().get(URL, headers={"Last-Event-ID": bad})
    by_parameter = Client().get(URL, {"last_event_id": bad})

    for response in (by_header, by_parameter):
        assert response.status_code == 400
        assert response.json()["error"]["code"] == "validation_error"
        assert "last_event_id" in response.json()["error"]["details"]


def test_a_browser_asking_for_text_event_stream_still_gets_a_readable_error() -> None:
    response = Client().get(URL, {"last_event_id": "abc"}, headers={"Accept": "text/event-stream"})

    assert response.status_code == 400
    assert json.loads(response.content)["error"]["code"] == "validation_error"


def test_the_header_wins_over_the_parameter() -> None:
    # a valid header with a broken parameter is fine; the reverse is refused
    assert (
        Client().get(URL, {"last_event_id": "abc"}, headers={"Last-Event-ID": "1-0"}).status_code
        == 200
    )
    assert (
        Client().get(URL, {"last_event_id": "1-0"}, headers={"Last-Event-ID": "abc"}).status_code
        == 400
    )


@override_settings(STREAM_MAX_CONNECTIONS=0)
def test_when_the_server_is_full_it_says_so_and_when_to_retry() -> None:
    response = Client().get(URL)

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "stream_busy"
    assert response["Retry-After"] == "3"


def test_the_response_is_an_unbuffered_event_stream() -> None:
    response = Client().get(URL)

    assert response.status_code == 200
    assert response["Content-Type"] == "text/event-stream; charset=utf-8"
    assert response["Cache-Control"] == "no-cache, no-transform"
    assert response["X-Accel-Buffering"] == "no"  # nginx must not hold events back


def test_through_the_real_endpoint_a_reconnect_with_the_header_gets_what_it_missed() -> None:
    """The phase's acceptance test: new loads arrive, and a dropped client resumes."""
    first, second, third = three_events()

    async def read(headers: dict[str, str], count: int) -> list[str]:
        response = await AsyncClient().get(URL, headers=headers)
        assert response.status_code == 200
        stream: AsyncIterator[bytes] = response.streaming_content  # type: ignore[attr-defined]
        out = []
        async for chunk in stream:
            out.append(chunk.decode())
            if len(out) == count:
                break
        await stream.aclose()  # type: ignore[attr-defined]
        return out

    chunks = run(read({"Last-Event-ID": first}, 3))

    assert chunks[0] == RETRY
    assert [parse(chunk)["id"] for chunk in chunks[1:]] == [second, third]
