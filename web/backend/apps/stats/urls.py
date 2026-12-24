from django.urls import path

from .views import StatsOverviewView, StatsRoutesView

urlpatterns = [
    path("stats/overview", StatsOverviewView.as_view(), name="stats-overview"),
    path("stats/routes", StatsRoutesView.as_view(), name="stats-routes"),
]
