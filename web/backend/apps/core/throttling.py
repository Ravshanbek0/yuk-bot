"""Rate limits for every public endpoint.

Limits are per client address and counted in the shared cache (Redis), so they hold
across processes. If the cache is down the limit is skipped rather than the request
refused: a broken limiter must not take the demo down with it.
"""

import logging
from typing import Any

from django.http import HttpRequest
from rest_framework.request import Request
from rest_framework.throttling import SimpleRateThrottle

logger = logging.getLogger(__name__)


class ScopedThrottle(SimpleRateThrottle):
    """Counts requests per client address inside one named scope (see THROTTLE_RATES)."""

    scope = "public"

    def get_cache_key(self, request: Request | HttpRequest, view: Any) -> str:
        return self.cache_format % {"scope": self.scope, "ident": self.get_ident(request)}  # type: ignore[arg-type]

    def allow_request(self, request: Request | HttpRequest, view: Any) -> bool:
        try:
            return super().allow_request(request, view)  # type: ignore[arg-type]
        except Exception:
            logger.warning("Rate limiter unavailable, request allowed (scope=%s)", self.scope)
            return True


class PublicThrottle(ScopedThrottle):
    scope = "public"


class StreamThrottle(ScopedThrottle):
    """Opening a live stream is costly (a held connection), so it has its own, lower limit."""

    scope = "stream"


class HealthThrottle(ScopedThrottle):
    """Health probes run every few seconds; they get a scope that fits that."""

    scope = "health"


class TelegramThrottle(ScopedThrottle):
    """Telegram delivers every user's message from a few addresses, so the limit is high."""

    scope = "telegram"
