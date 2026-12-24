from django.contrib import admin
from django.urls import path, include
from cargo.internal_views import InternalSourceGroupsView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("accounts.urls")),
    path("api/", include("cargo.urls")),
    path("api/", include("search.urls")),
    path("api/internal/source-groups/", InternalSourceGroupsView.as_view(), name="internal-source-groups"),
]
