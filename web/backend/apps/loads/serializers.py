from rest_framework import serializers

from apps.core.fields import UTCDateTimeField
from apps.geo.serializers import LocationRefSerializer, LocationSerializer
from apps.loads.models import Load

_LOAD_FIELDS = [
    "public_id",
    "origin",
    "destination",
    "cargo_type",
    "weight_tons",
    "volume_m3",
    "truck_type",
    "price_amount",
    "price_currency",
    "price_negotiable",
    "pickup_date",
    "posted_at",
    "expires_at",
    "status",
]


class LoadSerializer(serializers.ModelSerializer[Load]):
    """A load as listed and as streamed. Nothing here identifies a person: see Load."""

    origin = LocationRefSerializer(read_only=True)
    destination = LocationRefSerializer(read_only=True)
    posted_at = UTCDateTimeField(read_only=True)
    expires_at = UTCDateTimeField(read_only=True)

    class Meta:
        model = Load
        fields = _LOAD_FIELDS
        read_only_fields = _LOAD_FIELDS


class LoadDetailSerializer(LoadSerializer):
    origin = LocationSerializer(read_only=True)
    destination = LocationSerializer(read_only=True)

    class Meta(LoadSerializer.Meta):
        fields = [*_LOAD_FIELDS, "source", "repost_count", "parse_confidence"]
        read_only_fields = fields


class LoadPageSerializer(serializers.Serializer[dict[str, object]]):
    results = LoadSerializer(many=True)
    next_cursor = serializers.CharField(
        allow_null=True,
        help_text="Pass as `cursor` to get the next page; null on the last page.",
    )


class MapPlaceSerializer(LocationRefSerializer):
    pass


class MapRouteSerializer(serializers.Serializer[dict[str, object]]):
    origin = serializers.CharField(help_text="Slug of a place listed in `places`.")
    destination = serializers.CharField(help_text="Slug of a place listed in `places`.")
    count = serializers.IntegerField(help_text="Loads on this route that match the filters.")
    latest_posted_at = UTCDateTimeField()


class LoadMapSerializer(serializers.Serializer[dict[str, object]]):
    """Active loads folded into one entry per route, for drawing the map in one request."""

    generated_at = UTCDateTimeField(help_text="When this was computed; it is cached for seconds.")
    total_loads = serializers.IntegerField()
    places = MapPlaceSerializer(many=True)
    routes = MapRouteSerializer(many=True)
