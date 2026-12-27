"""Resume the demo's clock on the first data request after a pause (DEMO_CLOCK=inprocess).

The page's first requests would otherwise be answered from loads that expired while nobody was
watching. At most one check per CHECK_EVERY_SECONDS runs, and requests that arrive together
wait for it, so none of them sees the old times.
"""

import logging
import threading
import time
from collections.abc import Callable
from typing import Any

from asgiref.sync import iscoroutinefunction, markcoroutinefunction, sync_to_async
from django.conf import settings
from django.core.exceptions import MiddlewareNotUsed
from django.db import close_old_connections
from django.http import HttpRequest, HttpResponse

from apps.ingest import clock

logger = logging.getLogger(__name__)

CHECK_EVERY_SECONDS = 5.0
# Only the pages' data. Health checks and documentation must not wake the database.
WATCHED_PREFIXES = ("/api/v1/loads", "/api/v1/stats")

_lock = threading.Lock()
_last_check = float("-inf")


def check_now() -> None:
    """Run the pause check unless one ran a moment ago. Safe to call from many threads."""
    global _last_check
    with _lock:
        if time.monotonic() - _last_check < CHECK_EVERY_SECONDS:
            return
        try:
            clock.catch_up()
        except Exception:
            logger.exception("demo clock catch-up failed")
        finally:
            _last_check = time.monotonic()
            close_old_connections()


class DemoCatchUpMiddleware:
    sync_capable = True
    async_capable = True

    def __init__(self, get_response: Callable[[HttpRequest], Any]) -> None:
        if settings.DEMO_CLOCK != "inprocess":
            raise MiddlewareNotUsed
        self.get_response = get_response
        if iscoroutinefunction(get_response):
            markcoroutinefunction(self)

    def __call__(self, request: HttpRequest) -> Any:
        if iscoroutinefunction(self.get_response):
            return self._acall(request)
        if request.path.startswith(WATCHED_PREFIXES):
            check_now()
        return self.get_response(request)

    async def _acall(self, request: HttpRequest) -> HttpResponse:
        if request.path.startswith(WATCHED_PREFIXES):
            await sync_to_async(check_now, thread_sensitive=False)()
        response: HttpResponse = await self.get_response(request)
        return response
