from django.contrib import admin
from .models import UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ["telegram_user_id", "telegram_username", "first_name", "last_name", "is_registered", "subscription_tier", "created_at"]
    list_filter = ["is_registered", "subscription_tier"]
    search_fields = ["telegram_username", "first_name", "last_name", "phone_number"]
