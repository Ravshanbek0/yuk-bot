"""The live event log: a Redis Stream that is both the channel and the replay buffer.

Publishers append entries; every stream connection reads them. Because entries stay in the
stream (about EVENT_STREAM_MAXLEN of them), a client that drops and comes back can say "the
last event I saw was X" (`Last-Event-ID`) and be given everything after X. Entry ids are
assigned by Redis, increase with time and are used as the SSE event ids.

Events are announced only after the database transaction has committed (callers pass
`announce_created` to ingestion, which runs it from `transaction.on_commit`), so a
subscriber is never told about a load that a follow-up request cannot find.

Publishing never raises: if Redis is down the data is already safe in PostgreSQL, the
stream just misses the event. Clients that reconnect are told to reload (`stream.resync`).
"""

import json
import logging
import uuid
from collections.abc import Iterable
from functools import cache
from itertools import batched
from typing import Any

import redis
from django.conf import settings
from rest_framework.utils.encoders import JSONEncoder

from apps.loads.models import Load
from apps.loads.serializers import LoadSerializer

logger = logging.getLogger(__name__)

LOAD_CREATED = "load.created"
LOAD_EXPIRED = "load.expired"
STREAM_RESYNC = "stream.resync"

# `load.expired` carries ids in groups, so a sweep that expires hundreds of loads at once
# is a handful of events, not hundreds.
EXPIRED_PER_EVENT = 100


@cache
def _client(url: str) -> redis.Redis:
    return redis.Redis.from_url(
        url, decode_responses=True, socket_connect_timeout=1, socket_timeout=2
    )


def publish(event_type: str, payload: dict[str, Any]) -> str | None:
    """Append one event. Returns its id, or None when Redis could not be reached."""
    try:
        entry_id = _client(settings.REDIS_URL).xadd(
            settings.EVENT_STREAM_KEY,
            {
                "type": event_type,
                "data": json.dumps(payload, cls=JSONEncoder, separators=(",", ":")),
            },
            maxlen=settings.EVENT_STREAM_MAXLEN,
            approximate=True,
        )
    except redis.RedisError:
        logger.warning("Event %s not published: Redis unavailable", event_type)
        return None
    return str(entry_id)


def announce_created(loads: Iterable[Load]) -> None:
    ids = [load.pk for load in loads]
    fresh = Load.objects.filter(pk__in=ids).select_related("origin", "destination")
    for load in fresh.order_by("posted_at", "id"):
        publish(LOAD_CREATED, dict(LoadSerializer(load).data))


def announce_expired(public_ids: Iterable[uuid.UUID]) -> None:
    for group in batched(sorted(str(public_id) for public_id in public_ids), EXPIRED_PER_EVENT):
        publish(LOAD_EXPIRED, {"public_ids": list(group)})


def announce_resync(reason: str) -> None:
    """Tell connected pages to reload their data, e.g. after the demo data was rebuilt."""
    publish(STREAM_RESYNC, {"reason": reason})
