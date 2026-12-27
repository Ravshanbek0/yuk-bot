"""Cross-origin access for a site and an API on different hosts (Vercel and Render).

A browser lets a page read an answer from another host only if that host says so in
`Access-Control-Allow-Origin`. This middleware says so for the origins listed in
CORS_ALLOWED_ORIGINS and for no one else. The API is public and read-only and has no
cookies, so there is nothing else to configure: no credentials are ever allowed.

It is a few lines of our own instead of a package because that is all the site needs.
With an empty list (development, where the Vite server proxies /api) it does nothing.
"""

from collections.abc import Callable
from typing import Any

from asgiref.sync import iscoroutinefunction, markcoroutinefunction
from django.conf import settings
from django.http import HttpRequest, HttpResponse
from django.utils.cache import patch_vary_headers

PREFLIGHT_MAX_AGE_SECONDS = 600
ALLOWED_METHODS = "GET, HEAD, OPTIONS"
# `Last-Event-ID` is what an EventSource sends when it reconnects.
ALLOWED_HEADERS = "Accept, Content-Type, Last-Event-ID"


class CorsMiddleware:
    sync_capable = True
    async_capable = True

    def __init__(self, get_response: Callable[[HttpRequest], Any]) -> None:
        self.get_response = get_response
        if iscoroutinefunction(get_response):
            markcoroutinefunction(self)

    def __call__(self, request: HttpRequest) -> Any:
        if iscoroutinefunction(self.get_response):
            return self._acall(request)
        return self._call(request)

    def _call(self, request: HttpRequest) -> HttpResponse:
        origin = _allowed_origin(request)
        if origin is not None and _is_preflight(request):
            return _decorate(HttpResponse(status=204), origin, preflight=True)
        response = self.get_response(request)
        return response if origin is None else _decorate(response, origin)

    async def _acall(self, request: HttpRequest) -> HttpResponse:
        origin = _allowed_origin(request)
        if origin is not None and _is_preflight(request):
            return _decorate(HttpResponse(status=204), origin, preflight=True)
        response = await self.get_response(request)
        return response if origin is None else _decorate(response, origin)


def _allowed_origin(request: HttpRequest) -> str | None:
    origin = request.headers.get("Origin")
    if origin is not None and origin in settings.CORS_ALLOWED_ORIGINS:
        return origin
    return None


def _is_preflight(request: HttpRequest) -> bool:
    return request.method == "OPTIONS" and "Access-Control-Request-Method" in request.headers


def _decorate(response: HttpResponse, origin: str, preflight: bool = False) -> HttpResponse:
    response["Access-Control-Allow-Origin"] = origin
    # The answer depends on who asks: a cache must not hand it to another origin.
    patch_vary_headers(response, ["Origin"])
    if preflight:
        response["Access-Control-Allow-Methods"] = ALLOWED_METHODS
        response["Access-Control-Allow-Headers"] = ALLOWED_HEADERS
        response["Access-Control-Max-Age"] = str(PREFLIGHT_MAX_AGE_SECONDS)
    return response
