"""One error format for the whole API.

Every error, from a bad query parameter to an unknown URL to a server fault, has the
same body, so the frontend needs one error handler:

    {"error": {"code": "validation_error", "message": "...", "details": {...} | null}}

`code` is stable and meant for programs; `message` is for people and may change;
`details` carries per-field messages (validation) or the wait time (throttling).
Server faults never include exception text: it can contain internals.
"""

import math
from typing import Any

from django.http import HttpRequest, JsonResponse
from rest_framework import exceptions, serializers
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

_CODES = {
    400: "bad_request",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
    406: "not_acceptable",
    415: "unsupported_media_type",
    429: "throttled",
}


def error_body(code: str, message: str, details: Any = None) -> dict[str, Any]:
    return {"error": {"code": code, "message": message, "details": details}}


def _plain(detail: Any) -> Any:
    """DRF error details as plain JSON: `ErrorDetail` objects become strings."""
    if isinstance(detail, dict):
        return {str(key): _plain(value) for key, value in detail.items()}
    if isinstance(detail, list):
        return [_plain(item) for item in detail]
    return str(detail)


def exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    # DRF's own handler maps Http404 and PermissionDenied and sets headers such as
    # Retry-After; only the body is replaced.
    response = drf_exception_handler(exc, context)
    if response is None:
        return None  # not an API error: Django answers 500 through `server_error`

    if isinstance(exc, exceptions.ValidationError):
        body = error_body("validation_error", "The request is not valid.", _plain(exc.detail))
    elif isinstance(exc, exceptions.Throttled):
        seconds = getattr(exc, "wait", None)
        wait = None if seconds is None else math.ceil(seconds)
        body = error_body(
            "throttled", "Too many requests. Try again shortly.", {"retry_after_seconds": wait}
        )
    else:
        message = response.data.get("detail", "The request failed.")
        body = error_body(_CODES.get(response.status_code, "error"), str(message))
    response.data = body
    return response


# Django-level handlers, for errors that never reach a DRF view (unknown URL, server fault).


def bad_request(request: HttpRequest, exception: Exception | None = None) -> JsonResponse:
    return JsonResponse(
        error_body("bad_request", "The request could not be understood."), status=400
    )


def permission_denied(request: HttpRequest, exception: Exception | None = None) -> JsonResponse:
    return JsonResponse(error_body("forbidden", "Not allowed."), status=403)


def not_found(request: HttpRequest, exception: Exception | None = None) -> JsonResponse:
    return JsonResponse(error_body("not_found", "No such endpoint."), status=404)


def server_error(request: HttpRequest) -> JsonResponse:
    return JsonResponse(
        error_body("internal_error", "Something went wrong on our side."), status=500
    )


# The same shape for the OpenAPI schema, so the generated TypeScript has an error type.


class ErrorBodySerializer(serializers.Serializer[dict[str, Any]]):
    code = serializers.CharField(help_text="Stable machine-readable code, e.g. validation_error.")
    message = serializers.CharField(help_text="Human-readable summary. May change.")
    details = serializers.JSONField(
        allow_null=True,
        help_text="Per-field messages for validation errors, retry_after_seconds for throttling.",
    )


class ErrorSerializer(serializers.Serializer[dict[str, Any]]):
    error = ErrorBodySerializer()


def error_responses(*codes: int) -> dict[int, type[ErrorSerializer]]:
    """`responses=` entries for `extend_schema`: the documented error statuses of a view."""
    return dict.fromkeys(codes, ErrorSerializer)
