from collections.abc import Iterator

import pytest
import redis
from django.conf import settings
from django.core.cache import cache

from apps.geo.services.seed import SeedReport, seed_locations


@pytest.fixture
def locations(db: None) -> SeedReport:
    """The seeded places and aliases. Rolled back with each test's transaction."""
    return seed_locations()


@pytest.fixture(autouse=True)
def _empty_cache() -> Iterator[None]:
    """Rate-limit counters and cached figures must not leak from one test into the next."""
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def event_log() -> Iterator[redis.Redis]:
    """The live event stream, emptied before and after the test.

    Tests run against Redis database 15 (see config/settings/test.py), so this can never
    touch the stream of a development stack that shares the same Redis server.
    """
    client = redis.Redis.from_url(settings.REDIS_URL, decode_responses=True)
    client.delete(settings.EVENT_STREAM_KEY)
    yield client
    client.delete(settings.EVENT_STREAM_KEY)
    client.close()
