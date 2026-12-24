"""Query parameters of the load endpoints, validated in one place."""

from typing import Any

from rest_framework import serializers

from apps.loads.models import Currency
from apps.loads.vocab import CargoType, TruckType

STATUS_CHOICES = ("active", "expired", "all")
DEFAULT_PAGE_SIZE = 50
MAX_PAGE_SIZE = 100


class LoadFilterSerializer(serializers.Serializer[dict[str, Any]]):
    """Filters shared by the list and the map. Every one is optional; they combine with AND.

    A load that does not state a value (no weight, no price) never matches a filter on
    that value: filtering by weight returns loads that say their weight.
    """

    origin = serializers.SlugField(
        required=False, help_text="Slug of the place the load starts in."
    )
    destination = serializers.SlugField(required=False, help_text="Slug of the place it goes to.")
    origin_region = serializers.SlugField(
        required=False, help_text="Slug of a region: loads that start anywhere in it."
    )
    destination_region = serializers.SlugField(
        required=False, help_text="Slug of a region: loads that end anywhere in it."
    )
    cargo_type = serializers.ChoiceField(choices=CargoType.choices, required=False)
    truck_type = serializers.ChoiceField(choices=TruckType.choices, required=False)
    weight_min = serializers.DecimalField(
        max_digits=7, decimal_places=2, min_value=0, required=False, help_text="Tons, inclusive."
    )
    weight_max = serializers.DecimalField(
        max_digits=7, decimal_places=2, min_value=0, required=False, help_text="Tons, inclusive."
    )
    currency = serializers.ChoiceField(
        choices=Currency.choices,
        required=False,
        help_text="Only loads priced in this currency. Required with price_min or price_max.",
    )
    price_min = serializers.DecimalField(
        max_digits=14, decimal_places=2, min_value=0, required=False
    )
    price_max = serializers.DecimalField(
        max_digits=14, decimal_places=2, min_value=0, required=False
    )
    pickup_from = serializers.DateField(required=False, help_text="First pickup day, inclusive.")
    pickup_to = serializers.DateField(required=False, help_text="Last pickup day, inclusive.")
    posted_from = serializers.DateField(
        required=False, help_text="First day the load was posted, in Asia/Tashkent, inclusive."
    )
    posted_to = serializers.DateField(
        required=False, help_text="Last day the load was posted, in Asia/Tashkent, inclusive."
    )
    status = serializers.ChoiceField(
        choices=STATUS_CHOICES,
        default="active",
        help_text="`active` loads can still be taken; `expired` ones are kept for history.",
    )

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        errors: dict[str, list[str]] = {}
        for low, high in (
            ("weight_min", "weight_max"),
            ("price_min", "price_max"),
            ("pickup_from", "pickup_to"),
            ("posted_from", "posted_to"),
        ):
            if low in attrs and high in attrs and attrs[low] > attrs[high]:
                errors[low] = [f"Must not be greater than {high}."]
        # Sums and dollars are different quantities: comparing them would be meaningless.
        if ("price_min" in attrs or "price_max" in attrs) and "currency" not in attrs:
            errors["currency"] = ["Required when filtering by price."]
        if errors:
            raise serializers.ValidationError(errors)
        return attrs


class LoadListQuerySerializer(LoadFilterSerializer):
    limit = serializers.IntegerField(
        required=False, min_value=1, max_value=MAX_PAGE_SIZE, default=DEFAULT_PAGE_SIZE
    )
    cursor = serializers.CharField(
        required=False,
        max_length=200,
        help_text="The `next_cursor` of the previous page. Keep the filters the same.",
    )


class LoadMapQuerySerializer(LoadFilterSerializer):
    # The map shows what can be taken now, so there is no status to choose.
    status = None  # type: ignore[assignment]
