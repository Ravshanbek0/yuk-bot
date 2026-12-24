from django.urls import path
from .views import AISearchView

urlpatterns = [
    path("cargo/ai-search/", AISearchView.as_view(), name="cargo-ai-search"),
]
