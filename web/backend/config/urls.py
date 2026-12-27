from django.http import HttpRequest, JsonResponse
from django.urls import include, path, re_path

from apps.core.errors import error_body


def unknown_endpoint(request: HttpRequest, rest: str) -> JsonResponse:
    """Any other /api/v1 path: the standard error body, also while DEBUG shows HTML elsewhere."""
    return JsonResponse(error_body("not_found", "No such endpoint."), status=404)


urlpatterns = [
    path("api/v1/", include("apps.core.urls")),
    path("api/v1/", include("apps.loads.urls")),
    path("api/v1/", include("apps.geo.urls")),
    path("api/v1/", include("apps.stats.urls")),
    path("api/v1/", include("apps.tgbot.urls")),
    re_path(r"^api/v1/(?P<rest>.*)$", unknown_endpoint),
]

handler400 = "apps.core.errors.bad_request"
handler403 = "apps.core.errors.permission_denied"
handler404 = "apps.core.errors.not_found"
handler500 = "apps.core.errors.server_error"
