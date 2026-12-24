from typing import Any

from rest_framework import serializers

from apps.geo.models import Location, Region


class RegionSerializer(serializers.ModelSerializer[Region]):
    class Meta:
        model = Region
        fields = ["slug", "name_uz", "name_ru", "name_en"]


class LocationRefSerializer(serializers.ModelSerializer[Location]):
    """A place inside another object (a load, a route): names and coordinates, no region."""

    class Meta:
        model = Location
        fields = [
            "slug",
            "kind",
            "country_code",
            "name_uz",
            "name_ru",
            "name_en",
            "latitude",
            "longitude",
        ]
        read_only_fields = fields


class LocationSerializer(LocationRefSerializer):
    """A place on its own (autocomplete, load detail): the reference plus its region."""

    region = RegionSerializer(read_only=True, allow_null=True)

    class Meta(LocationRefSerializer.Meta):
        fields = [*LocationRefSerializer.Meta.fields, "region"]
        read_only_fields = fields


class LocationSuggestionSerializer(LocationSerializer):
    matched_alias = serializers.CharField(
        allow_null=True,
        read_only=True,
        help_text="The written form that matched the query; null when no query was given.",
    )

    class Meta(LocationSerializer.Meta):
        fields = [*LocationSerializer.Meta.fields, "matched_alias"]


class LocationQuerySerializer(serializers.Serializer[dict[str, Any]]):
    q = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=100,
        help_text="Part of a place name in Uzbek Latin, Uzbek Cyrillic, Russian or English; "
        "common misspellings match too. Without it, the regional centres are returned.",
    )
    limit = serializers.IntegerField(required=False, min_value=1, max_value=25, default=10)
