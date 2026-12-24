from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.throttling import HealthThrottle

from .serializers import HealthSerializer
from .services.health import build_report


class HealthView(APIView):
    """Reports whether the database and Redis answer, and which data source is active."""

    authentication_classes: list[type] = []
    permission_classes = [AllowAny]
    throttle_classes = [HealthThrottle]

    @extend_schema(
        operation_id="health",
        tags=["system"],
        responses={200: HealthSerializer, 503: HealthSerializer},
    )
    def get(self, request: Request) -> Response:
        report = build_report()
        body = HealthSerializer(
            {
                "status": report.status,
                "database": report.database,
                "redis": report.redis,
                "data_source": report.data_source,
            }
        ).data
        code = status.HTTP_200_OK if report.ok else status.HTTP_503_SERVICE_UNAVAILABLE
        return Response(body, status=code)
