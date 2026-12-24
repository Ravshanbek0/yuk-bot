import hashlib
import json
from typing import Any
from uuid import UUID

from django.conf import settings
from django.http import Http404, StreamingHttpResponse
from django.http.response import HttpResponseBase
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.exceptions import ValidationError
from rest_framework.renderers import BaseRenderer, JSONRenderer
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.cache import cached
from apps.core.errors import error_body, error_responses
from apps.core.params import parse_query
from apps.core.throttling import StreamThrottle
from apps.loads.filters import LoadListQuerySerializer, LoadMapQuerySerializer
from apps.loads.models import Load
from apps.loads.serializers import LoadDetailSerializer, LoadMapSerializer, LoadPageSerializer
from apps.loads.services.queries import InvalidCursor, filtered_loads, load_page, route_map
from apps.loads.stream import EVENT_ID, event_stream, open_streams

# The map is the same for everyone and changes every few seconds at most (one new load per
# 10-25 s); the live stream keeps an open page current, so a few seconds of caching costs
# nothing visible and spares the database a GROUP BY per visitor.
MAP_CACHE_SECONDS = 5


class LoadListView(APIView):
    """Loads, newest first, with filters and cursor pagination."""

    @extend_schema(
        operation_id="loads_list",
        tags=["loads"],
        parameters=[LoadListQuerySerializer],
        responses={200: LoadPageSerializer, **error_responses(400, 429)},
    )
    def get(self, request: Request) -> Response:
        params = parse_query(LoadListQuerySerializer, request)
        limit, cursor = params.pop("limit"), params.pop("cursor", None)
        try:
            page = load_page(filtered_loads(params), limit=limit, cursor=cursor)
        except InvalidCursor as error:
            raise ValidationError({"cursor": [str(error)]}) from error
        return Response(
            LoadPageSerializer({"results": page.items, "next_cursor": page.next_cursor}).data
        )


class LoadDetailView(APIView):
    """One load by its public id. Expired loads stay readable, so shared links keep working."""

    @extend_schema(
        operation_id="loads_retrieve",
        tags=["loads"],
        parameters=[OpenApiParameter("public_id", str, OpenApiParameter.PATH)],
        responses={200: LoadDetailSerializer, **error_responses(404, 429)},
    )
    def get(self, request: Request, public_id: UUID) -> Response:
        try:
            load = Load.objects.select_related("origin__region", "destination__region").get(
                public_id=public_id
            )
        except Load.DoesNotExist as error:
            raise Http404 from error
        return Response(LoadDetailSerializer(load).data)


class LoadMapView(APIView):
    """Active loads folded into one entry per route: what the map draws."""

    @extend_schema(
        operation_id="loads_map",
        tags=["loads"],
        parameters=[LoadMapQuerySerializer],
        responses={200: LoadMapSerializer, **error_responses(400, 429)},
    )
    def get(self, request: Request) -> Response:
        params = parse_query(LoadMapQuerySerializer, request)
        digest = hashlib.sha256(
            json.dumps(params, sort_keys=True, default=str).encode()
        ).hexdigest()
        summary = cached(f"map:{digest[:32]}", MAP_CACHE_SECONDS, lambda: route_map(params))
        return Response(self._body(summary))

    @staticmethod
    def _body(summary: Any) -> dict[str, Any]:
        return LoadMapSerializer(
            {
                "generated_at": summary.generated_at,
                "total_loads": summary.total_loads,
                "places": summary.places,
                "routes": [
                    {
                        "origin": route.origin,
                        "destination": route.destination,
                        "count": route.count,
                        "latest_posted_at": route.latest_posted_at,
                    }
                    for route in summary.routes
                ],
            }
        ).data


class EventStreamRenderer(BaseRenderer):
    """Lets `Accept: text/event-stream` through content negotiation (EventSource sends it)."""

    media_type = "text/event-stream"
    format = "sse"
    charset = "utf-8"

    def render(
        self, data: Any, accepted_media_type: str | None = None, renderer_context: Any = None
    ) -> bytes:
        # Only errors reach here (the stream itself is returned as a raw streaming response).
        return b"" if data is None else json.dumps(data).encode()


class LoadStreamView(APIView):
    """Server-Sent Events: `load.created`, `load.expired`, `heartbeat`, `stream.resync`."""

    renderer_classes = [JSONRenderer, EventStreamRenderer]
    throttle_classes = [StreamThrottle]

    @extend_schema(
        operation_id="loads_stream",
        tags=["loads"],
        parameters=[
            OpenApiParameter(
                "last_event_id",
                str,
                OpenApiParameter.QUERY,
                required=False,
                description="Resume after this event id. Browsers send the `Last-Event-ID` "
                "header on their own when a stream drops; use this when you create a new "
                "connection yourself. The header wins if both are given.",
            ),
            OpenApiParameter(
                "Last-Event-ID",
                str,
                OpenApiParameter.HEADER,
                required=False,
                description="Event id of the last event received.",
            ),
        ],
        responses={
            (200, "text/event-stream"): OpenApiTypes.STR,
            **error_responses(400, 429, 503),
        },
        description=(
            "A long-lived response of `text/event-stream`. Events:\n\n"
            "* `load.created`: data is a load, the same object `GET /loads` returns.\n"
            '* `load.expired`: data is `{"public_ids": [...]}`.\n'
            '* `heartbeat`: data is `{"time": ...}`, sent when nothing else happens, no id.\n'
            "* `stream.resync`: events may have been missed; reload `GET /loads/map`.\n\n"
            "Events carry ids. Applying one twice is harmless (a created load replaces the "
            "one with the same `public_id`; an expired id that is not shown is ignored), so "
            "after a resync a client can simply reload and carry on. The server ends each "
            "connection after a while; reconnecting with `Last-Event-ID` loses nothing."
        ),
    )
    def get(self, request: Request) -> HttpResponseBase:
        last_event_id = request.headers.get("Last-Event-ID") or request.query_params.get(
            "last_event_id"
        )
        if last_event_id is not None and not EVENT_ID.match(last_event_id):
            raise ValidationError({"last_event_id": ["Not an event id returned by this stream."]})
        if open_streams() >= settings.STREAM_MAX_CONNECTIONS:
            busy = Response(
                error_body("stream_busy", "Too many live connections. Try again shortly."),
                status=503,
            )
            busy["Retry-After"] = str(settings.STREAM_RETRY_MS // 1000)
            return busy

        stream = StreamingHttpResponse(
            event_stream(last_event_id), content_type="text/event-stream; charset=utf-8"
        )
        stream["Cache-Control"] = "no-cache, no-transform"
        stream["X-Accel-Buffering"] = "no"  # tell nginx not to hold the stream back
        return stream
