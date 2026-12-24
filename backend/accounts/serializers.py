from rest_framework import serializers
from .models import UserProfile


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = [
            "id",
            "telegram_user_id",
            "telegram_username",
            "first_name",
            "last_name",
            "phone_number",
            "is_registered",
            "subscription_tier",
            "created_at",
        ]
        read_only_fields = ["id", "telegram_user_id", "is_registered", "subscription_tier", "created_at"]


class UserProfileUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = ["phone_number", "first_name", "last_name"]
