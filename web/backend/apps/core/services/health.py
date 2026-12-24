"""Health checks. Business logic lives here; the view only formats the result."""

import logging
from dataclasses import dataclass
from typing import Literal

import redis
from django.conf import settings
from django.db import DatabaseError, connection

logger = logging.getLogger(__name__)

CheckResult = Literal["ok", "down"]

# A health probe must answer quickly even when a dependency hangs.
REDIS_TIMEOUT_SECONDS = 1


@dataclass(frozen=True)
class HealthReport:
    database: CheckResult
    redis: CheckResult
    data_source: str

    @property
    def ok(self) -> bool:
        return self.database == "ok" and self.redis == "ok"

    @property
    def status(self) -> Literal["ok", "degraded"]:
        return "ok" if self.ok else "degraded"


def check_database() -> CheckResult:
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except DatabaseError as exc:
        # Log the error class only: messages can contain connection details.
        logger.warning("Health check: database is down (%s)", type(exc).__name__)
        return "down"
    return "ok"


def check_redis() -> CheckResult:
    client = redis.Redis.from_url(
        settings.REDIS_URL,
        socket_connect_timeout=REDIS_TIMEOUT_SECONDS,
        socket_timeout=REDIS_TIMEOUT_SECONDS,
    )
    try:
        client.ping()
    except redis.RedisError as exc:
        logger.warning("Health check: redis is down (%s)", type(exc).__name__)
        return "down"
    finally:
        client.close()
    return "ok"


def build_report() -> HealthReport:
    return HealthReport(
        database=check_database(),
        redis=check_redis(),
        data_source=settings.DATA_SOURCE,
    )
