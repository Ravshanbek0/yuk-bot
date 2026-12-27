"""Server-Sent Events over the event log.

One connection is one async task holding one Redis connection that waits on the stream
(XREAD BLOCK). That is cheap for a demo and simple to explain; if thousands of readers were
expected, a single shared reader fanning out to in-process queues would replace it.

Format of what is sent (https://html.spec.whatwg.org/multipage/server-sent-events.html):

    id: 1735030000123-0        <- Redis entry id; the browser sends it back as Last-Event-ID
    event: load.created
    data: {...}

`heartbeat` events have no id, so they never move the client's resume position.
"""

import asyncio
import json
import logging
import re
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import cast

import redis.asyncio as aioredis
from django.conf import settings
from redis.exceptions import RedisError

from apps.ingest import clock
from apps.loads.events import STREAM_RESYNC

logger = logging.getLogger(__name__)

EVENT_ID = re.compile(r"^\d{1,20}-\d{1,20}$")
HEARTBEAT = "heartbeat"

_open_streams = 0

# What the Redis client returns for these calls when `decode_responses=True`; its own type
# hints are too loose to say so.
type Entry = tuple[str, dict[str, str]]
type ReadReply = list[tuple[str, list[Entry]]]


def open_streams() -> int:
    return _open_streams


def parse_event_id(value: str) -> tuple[int, int]:
    millis, sequence = value.split("-")
    return int(millis), int(sequence)


def format_event(event: str, data: str, event_id: str | None = None) -> str:
    # Newlines would end the field early; `data` is single-line JSON, which never has any.
    head = f"id: {event_id}\n" if event_id else ""
    return f"{head}event: {event}\ndata: {data}\n\n"


async def event_stream(last_event_id: str | None) -> AsyncIterator[str]:
    """Yield SSE text: events after `last_event_id` (or only new ones), then live ones."""
    global _open_streams
    _open_streams += 1
    key = settings.EVENT_STREAM_KEY
    heartbeat = settings.STREAM_HEARTBEAT_SECONDS
    loop = asyncio.get_running_loop()
    deadline = loop.time() + settings.STREAM_MAX_SECONDS
    client = aioredis.Redis.from_url(
        settings.REDIS_URL,
        decode_responses=True,
        socket_connect_timeout=2,
        socket_timeout=heartbeat + 5,
    )
    try:
        yield f"retry: {settings.STREAM_RETRY_MS}\n\n"

        newest = cast(list[Entry], await client.xrevrange(key, count=1))
        newest_id = newest[0][0] if newest else "0-0"

        position = newest_id
        if last_event_id is not None:
            oldest = cast(list[Entry], await client.xrange(key, count=1))
            # The log keeps only the latest events. If the client's position is older than
            # the oldest one kept (or the log is gone), events may be missing: say so.
            gap = not oldest or parse_event_id(last_event_id) < parse_event_id(oldest[0][0])
            if gap:
                body = json.dumps({"reason": "history_unavailable"})
                yield format_event(STREAM_RESYNC, body, newest_id)
            else:
                position = last_event_id

        # With DEMO_CLOCK=inprocess the demo only moves while someone watches. Started after the
        # position above is fixed, so anything the clock announces reaches this stream.
        clock.ensure_running(open_streams)

        while (remaining := deadline - loop.time()) > 0:
            wait_ms = max(1, int(min(heartbeat, remaining) * 1000))
            reply = cast(ReadReply, await client.xread({key: position}, block=wait_ms, count=100))
            if not reply:
                stamp = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
                yield format_event(HEARTBEAT, json.dumps({"time": stamp}))
                continue
            for _name, entries in reply:
                for entry_id, fields in entries:
                    yield format_event(fields["type"], fields["data"], entry_id)
                    position = entry_id
        # Time is up: end cleanly. The browser reconnects by itself and sends Last-Event-ID.
    except RedisError:
        logger.warning("Event stream ended: Redis unavailable")
    finally:
        _open_streams -= 1
        await client.aclose()
