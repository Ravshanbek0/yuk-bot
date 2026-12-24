from django.urls import path
from .views import TelegramAuthView, ProfileView, DevLoginView

urlpatterns = [
    path("telegram/", TelegramAuthView.as_view(), name="telegram-auth"),
    path("dev-login/", DevLoginView.as_view(), name="dev-login"),
    path("profile/me/", ProfileView.as_view(), name="profile-me"),
]
