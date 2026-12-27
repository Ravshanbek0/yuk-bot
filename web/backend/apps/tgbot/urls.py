from django.urls import path

from .views import WebhookView

urlpatterns = [
    path("telegram/webhook", WebhookView.as_view(), name="telegram-webhook"),
]
