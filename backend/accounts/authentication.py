"""
UserProfile uchun maxsus JWT autentifikatsiya.
Standart JWTAuthentication Django User modeli + 'user_id' claim'ini kutadi,
lekin bizda UserProfile (oddiy User emas) va 'user_profile_id' claim bor.
"""
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed
from .models import UserProfile


class ProfileJWTAuthentication(JWTAuthentication):
    def get_user(self, validated_token):
        profile_id = validated_token.get("user_profile_id")
        if profile_id is None:
            raise AuthenticationFailed("Token'da user_profile_id yo'q", code="no_profile_id")
        try:
            return UserProfile.objects.get(id=profile_id)
        except UserProfile.DoesNotExist:
            raise AuthenticationFailed("Profil topilmadi", code="profile_not_found")
