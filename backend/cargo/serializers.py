from rest_framework import serializers
from .models import CargoListing, SourceGroup


class CargoListingSerializer(serializers.ModelSerializer):
    source_title = serializers.SerializerMethodField()
    time_ago = serializers.SerializerMethodField()

    class Meta:
        model = CargoListing
        fields = [
            "id",
            "source_title",
            "raw_text",
            "origin_region",
            "destination_region",
            "cargo_type",
            "cargo_weight_kg",
            "cargo_volume_m3",
            "vehicle_type",
            "price",
            "contact_info",
            "posted_at",
            "time_ago",
            "is_active",
        ]

    def get_source_title(self, obj):
        return obj.source_group.title if obj.source_group else None

    def get_time_ago(self, obj):
        from django.utils import timezone
        from django.utils.timesince import timesince
        return timesince(obj.posted_at, timezone.now())


class CargoListingCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = CargoListing
        fields = [
            "source_group",
            "telegram_message_id",
            "raw_text",
            "content_hash",
            "listing_key",
            "origin_region",
            "destination_region",
            "cargo_type",
            "cargo_weight_kg",
            "cargo_volume_m3",
            "vehicle_type",
            "price",
            "contact_info",
            "posted_at",
            "ai_parsed",
            "ai_confidence",
        ]


class SourceGroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = SourceGroup
        fields = "__all__"
