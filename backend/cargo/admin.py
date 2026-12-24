from django.contrib import admin
from .models import CargoListing, SourceGroup


@admin.register(SourceGroup)
class SourceGroupAdmin(admin.ModelAdmin):
    list_display = ["title", "telegram_chat_id", "username", "is_active", "last_scraped_at"]
    list_filter = ["is_active"]
    search_fields = ["title", "username"]


@admin.register(CargoListing)
class CargoListingAdmin(admin.ModelAdmin):
    list_display = [
        "origin_region", "destination_region", "cargo_type",
        "cargo_weight_kg", "vehicle_type", "price", "posted_at", "is_active"
    ]
    list_filter = ["is_active", "ai_parsed", "cargo_type", "vehicle_type"]
    search_fields = ["raw_text", "origin_region", "destination_region", "contact_info"]
    readonly_fields = ["ai_parsed", "ai_confidence", "created_at"]
    date_hierarchy = "posted_at"
