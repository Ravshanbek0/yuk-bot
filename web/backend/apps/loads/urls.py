from django.urls import path

from .views import LoadDetailView, LoadListView, LoadMapView, LoadStreamView

urlpatterns = [
    path("loads", LoadListView.as_view(), name="loads-list"),
    # Fixed words first; the detail route only matches a UUID, so there is no clash.
    path("loads/map", LoadMapView.as_view(), name="loads-map"),
    path("loads/stream", LoadStreamView.as_view(), name="loads-stream"),
    path("loads/<uuid:public_id>", LoadDetailView.as_view(), name="loads-detail"),
]
