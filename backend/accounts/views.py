from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework_simplejwt.tokens import RefreshToken
from .models import UserProfile
from .serializers import UserProfileSerializer, UserProfileUpdateSerializer
from .telegram_auth import verify_telegram_init_data, verify_telegram_login_widget


def issue_tokens(profile):
    """UserProfile uchun JWT access/refresh token yaratadi."""
    refresh = RefreshToken()
    refresh["user_profile_id"] = profile.id
    refresh["telegram_user_id"] = profile.telegram_user_id
    return {"access": str(refresh.access_token), "refresh": str(refresh)}


class DevLoginView(APIView):
    """
    FAQAT DEBUG=True da ishlaydi — Telegram'siz, brauzerda sinash uchun.
    Production'da (DEBUG=False) 403 qaytaradi.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        if not settings.DEBUG:
            return Response(
                {"error": "Dev login faqat development rejimida mavjud"},
                status=status.HTTP_403_FORBIDDEN,
            )
        tg_id = int(request.data.get("telegram_user_id", 99999999))
        profile, created = UserProfile.objects.get_or_create(
            telegram_user_id=tg_id,
            defaults={
                "first_name": "Dev",
                "last_name": "User",
                "telegram_username": "dev_user",
                "is_registered": True,
            },
        )
        tokens = issue_tokens(profile)
        return Response({
            **tokens,
            "profile": UserProfileSerializer(profile).data,
            "is_new_user": created,
        })


class TelegramAuthView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        init_data = request.data.get("init_data")
        widget_data = request.data.get("widget_data")

        user_data = None

        if init_data:
            user_data = verify_telegram_init_data(init_data)
        elif widget_data:
            user_data = verify_telegram_login_widget(dict(widget_data))

        if not user_data:
            return Response(
                {"error": "Telegram autentifikatsiyasi muvaffaqiyatsiz"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        telegram_user_id = user_data.get("id")
        if not telegram_user_id:
            return Response(
                {"error": "Foydalanuvchi ID topilmadi"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        profile, created = UserProfile.objects.get_or_create(
            telegram_user_id=telegram_user_id,
            defaults={
                "telegram_username": user_data.get("username"),
                "first_name": user_data.get("first_name", ""),
                "last_name": user_data.get("last_name", ""),
            },
        )

        if not created:
            profile.telegram_username = user_data.get("username", profile.telegram_username)
            profile.first_name = user_data.get("first_name", profile.first_name)
            profile.last_name = user_data.get("last_name", profile.last_name)
            profile.save(update_fields=["telegram_username", "first_name", "last_name"])

        # JWT token generatsiya (profile.id ni sub sifatida ishlatamiz)
        refresh = RefreshToken()
        refresh["user_profile_id"] = profile.id
        refresh["telegram_user_id"] = profile.telegram_user_id

        return Response({
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "profile": UserProfileSerializer(profile).data,
            "is_new_user": created,
        })


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def _get_profile(self, request):
        profile_id = request.auth.get("user_profile_id")
        try:
            return UserProfile.objects.get(id=profile_id)
        except UserProfile.DoesNotExist:
            return None

    def get(self, request):
        profile = self._get_profile(request)
        if not profile:
            return Response({"error": "Profil topilmadi"}, status=status.HTTP_404_NOT_FOUND)
        return Response(UserProfileSerializer(profile).data)

    def patch(self, request):
        profile = self._get_profile(request)
        if not profile:
            return Response({"error": "Profil topilmadi"}, status=status.HTTP_404_NOT_FOUND)

        serializer = UserProfileUpdateSerializer(profile, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            if request.data.get("phone_number"):
                profile.is_registered = True
                profile.save(update_fields=["is_registered"])
            return Response(UserProfileSerializer(profile).data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
