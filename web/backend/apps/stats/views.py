from typing import Any

from django.conf import settings
from drf_spectacular.utils import extend_schema
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.cache import cached
from apps.core.errors import error_responses
from apps.core.params import parse_query
from apps.stats.serializers import (
    OverviewSerializer,
    RouteStatsQuerySerializer,
    RouteStatsSerializer,
)
from apps.stats.services import figures

# Figures that move slowly and are expensive relative to a list query, so they are shared.
OVERVIEW_CACHE_SECONDS = 15
ROUTES_CACHE_SECONDS = 60


def _source() -> dict[str, Any]:
    return {"data_source": settings.DATA_SOURCE, "is_demo": settings.DATA_SOURCE == "demo"}


class StatsOverviewView(APIView):
    """Counts of what is on offer now."""

    @extend_schema(
        operation_id="stats_overview",
        tags=["stats"],
        responses={200: OverviewSerializer, **error_responses(429)},
    )
    def get(self, request: Request) -> Response:
        result = cached("stats:overview", OVERVIEW_CACHE_SECONDS, figures.overview)
        return Response(
            OverviewSerializer(
                {
                    **_source(),
                    "generated_at": result.generated_at,
                    "active_loads": result.active_loads,
                    "active_routes": result.active_routes,
                    "posted_last_24h": result.posted_last_24h,
                    "active_by_cargo_type": [
                        {"cargo_type": item.cargo_type, "count": item.count}
                        for item in result.active_by_cargo_type
                    ],
                }
            ).data
        )


class StatsRoutesView(APIView):
    """The busiest routes of a period, with median prices per currency."""

    @extend_schema(
        operation_id="stats_routes",
        tags=["stats"],
        parameters=[RouteStatsQuerySerializer],
        responses={200: RouteStatsSerializer, **error_responses(400, 429)},
    )
    def get(self, request: Request) -> Response:
        query = parse_query(RouteStatsQuerySerializer, request)
        days, limit = query["days"], query["limit"]
        result = cached(
            f"stats:routes:{days}:{limit}",
            ROUTES_CACHE_SECONDS,
            lambda: figures.busiest_routes(days, limit),
        )
        return Response(
            RouteStatsSerializer(
                {
                    **_source(),
                    "generated_at": result.generated_at,
                    "window_days": result.window_days,
                    "routes": [
                        {
                            "origin": route.origin,
                            "destination": route.destination,
                            "loads": route.loads,
                            "prices": [
                                {
                                    "currency": price.currency,
                                    "sample_size": price.sample_size,
                                    "median_price": price.median_price,
                                }
                                for price in route.prices
                            ],
                        }
                        for route in result.routes
                    ],
                }
            ).data
        )
