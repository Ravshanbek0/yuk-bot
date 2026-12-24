import json
from typing import Any, cast

import redis
from django.conf import settings


def read_log(client: redis.Redis) -> list[tuple[str, dict[str, Any]]]:
    """Every (event type, decoded data) in the live event log, oldest first.

    The Redis client's own type hints cover both `bytes` and `str` replies; the `event_log`
    fixture connects with `decode_responses=True`, so the replies are text.
    """
    rows = cast(list[tuple[str, dict[str, str]]], client.xrange(settings.EVENT_STREAM_KEY))
    return [(fields["type"], json.loads(fields["data"])) for _id, fields in rows]
