"""A cache read that cannot take a request down."""

import logging
from collections.abc import Callable

from django.core.cache import cache

logger = logging.getLogger(__name__)


def cached[T](key: str, seconds: int, compute: Callable[[], T]) -> T:
    """`compute()` at most once per `seconds` for this key.

    The cached values here are aggregates that are cheap to be a little stale and
    expensive to recompute on every request. If the cache is unreachable the value is
    simply computed, so a Redis outage makes the API slower, not broken.
    """
    try:
        hit = cache.get(key)
        if hit is not None:
            return hit  # type: ignore[no-any-return]
    except Exception:
        logger.warning("Cache unavailable, computing directly (key=%s)", key.split(":")[0])
        return compute()
    value = compute()
    try:
        cache.set(key, value, seconds)
    except Exception:
        logger.warning("Cache unavailable, value not stored (key=%s)", key.split(":")[0])
    return value
