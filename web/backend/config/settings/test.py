"""Settings for tests, linting and type checking.

The defaults below let tools run without a .env file. They are fixed test values,
not secrets. Point DATABASE_URL at a real PostgreSQL: tests never use SQLite,
because the project relies on PostgreSQL behaviour (indexes, EXPLAIN, JSON).
"""

import os
from urllib.parse import urlsplit

os.environ.setdefault("DJANGO_SECRET_KEY", "test-only-value-not-a-secret")
os.environ.setdefault("DATABASE_URL", "postgres://lfm:lfm@localhost:5440/lfm")
os.environ.setdefault("REDIS_URL", "redis://localhost:6380/0")

from .base import *

# Run Celery tasks inline so tests need no worker.
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True

# Tests use their own Redis database (15), so they can never touch the live stream or the
# counters of a running development stack that shares the same Redis server.
REDIS_URL = urlsplit(REDIS_URL)._replace(path="/15").geturl()
CELERY_BROKER_URL = REDIS_URL
CELERY_RESULT_BACKEND = REDIS_URL
# Rate-limit counters and cached statistics live in process memory in tests.
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
STREAM_HEARTBEAT_SECONDS = 1
STREAM_MAX_SECONDS = 3
