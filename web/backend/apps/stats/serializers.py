from typing import Any

from rest_framework import serializers

from apps.core.fields import UTCDateTimeField
from apps.geo.serializers import LocationRefSerializer
from apps.loads.models import Currency
from apps.loads.vocab import CargoType


class _StatsBase(serializers.Serializer[dict[str, Any]]):
    data_source = serializers.CharField(help_text="Where the loads come from, e.g. `demo`.")
    is_demo = serializers.BooleanField(
        help_text="True while the data is synthetic. Show it wherever these figures are shown."
    )
    generated_at = UTCDateTimeField(help_text="When this was computed; it is cached for a while.")


class CargoCountSerializer(serializers.Serializer[dict[str, Any]]):
    cargo_type = serializers.ChoiceField(choices=CargoType.choices)
    count = serializers.IntegerField()


class OverviewSerializer(_StatsBase):
    active_loads = serializers.IntegerField()
    active_routes = serializers.IntegerField(help_text="Distinct origin and destination pairs.")
    posted_last_24h = serializers.IntegerField(help_text="Loads posted in the last 24 hours.")
    active_by_cargo_type = CargoCountSerializer(many=True)


class PriceFigureSerializer(serializers.Serializer[dict[str, Any]]):
    currency = serializers.ChoiceField(choices=Currency.choices)
    sample_size = serializers.IntegerField(help_text="Loads with a stated price in this currency.")
    median_price = serializers.DecimalField(
        max_digits=14,
        decimal_places=2,
        allow_null=True,
        help_text="Null when sample_size is below 5: too few to be a figure.",
    )


class RouteFigureSerializer(serializers.Serializer[dict[str, Any]]):
    origin = LocationRefSerializer()
    destination = LocationRefSerializer()
    loads = serializers.IntegerField(help_text="Loads posted on this route in the window.")
    prices = PriceFigureSerializer(
        many=True, help_text="One entry per currency that appears; currencies are never mixed."
    )


class RouteStatsSerializer(_StatsBase):
    window_days = serializers.IntegerField()
    routes = RouteFigureSerializer(many=True)


class RouteStatsQuerySerializer(serializers.Serializer[dict[str, Any]]):
    days = serializers.IntegerField(required=False, min_value=1, max_value=90, default=30)
    limit = serializers.IntegerField(required=False, min_value=1, max_value=50, default=10)
