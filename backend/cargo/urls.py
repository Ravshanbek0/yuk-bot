from django.urls import path
from .views import (
    CargoSearchView,
    CargoDetailView,
    CargoCreateView,
    CargoCloseView,
    RegionsView,
    CargoTypesView,
    VehicleTypesView,
)

urlpatterns = [
    path("cargo/search/", CargoSearchView.as_view(), name="cargo-search"),
    path("cargo/<int:pk>/", CargoDetailView.as_view(), name="cargo-detail"),
    path("cargo/create/", CargoCreateView.as_view(), name="cargo-create"),
    path("cargo/close/", CargoCloseView.as_view(), name="cargo-close"),
    path("regions/", RegionsView.as_view(), name="regions"),
    path("cargo-types/", CargoTypesView.as_view(), name="cargo-types"),
    path("vehicle-types/", VehicleTypesView.as_view(), name="vehicle-types"),
]
