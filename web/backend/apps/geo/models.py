from django.db import models
from django.db.models import Q


class Region(models.Model):
    """One of the 14 administrative units of Uzbekistan."""

    slug = models.SlugField(max_length=40, unique=True)
    name_uz = models.CharField(max_length=100)
    name_ru = models.CharField(max_length=100)
    name_en = models.CharField(max_length=100)

    class Meta:
        ordering = ["slug"]

    def __str__(self) -> str:
        return self.name_en


class LocationKind(models.TextChoices):
    REGION_CENTRE = "region_centre"
    DISTRICT_TOWN = "district_town"
    FOREIGN = "foreign"


class Location(models.Model):
    """A place a load can start or end: a town in Uzbekistan or a foreign destination."""

    slug = models.SlugField(max_length=40, unique=True)
    kind = models.CharField(max_length=20, choices=LocationKind)
    # Null only for foreign places; the constraint below enforces both directions.
    region = models.ForeignKey(
        Region, null=True, on_delete=models.PROTECT, related_name="locations"
    )
    country_code = models.CharField(max_length=2)
    name_uz = models.CharField(max_length=100)
    name_ru = models.CharField(max_length=100)
    name_en = models.CharField(max_length=100)
    latitude = models.FloatField()
    longitude = models.FloatField()
    # Source of the coordinates (GeoNames, CC BY 4.0). Also makes the seed re-checkable.
    geonames_id = models.PositiveIntegerField(unique=True)

    class Meta:
        ordering = ["slug"]
        constraints = [
            models.CheckConstraint(
                condition=Q(latitude__gte=-90, latitude__lte=90)
                & Q(longitude__gte=-180, longitude__lte=180),
                name="geo_location_coordinates_valid",
            ),
            models.CheckConstraint(
                condition=(Q(kind="foreign") & Q(region__isnull=True))
                | (~Q(kind="foreign") & Q(region__isnull=False)),
                name="geo_location_region_iff_domestic",
            ),
        ]

    def __str__(self) -> str:
        return self.name_en


class AliasKind(models.TextChoices):
    UZ_LATN = "uz_latn"
    UZ_CYRL = "uz_cyrl"
    RU = "ru"
    EN = "en"
    VARIANT = "variant"
    TYPO = "typo"
    # "Farg'ona viloyati" and similar: the whole region, resolved to its centre.
    REGION = "region"


class LocationAlias(models.Model):
    """A way people write a place: other scripts, languages, common misspellings.

    `normalized` is unique across all places on purpose. One written form must mean
    exactly one place, so resolving a name never has to guess between two.
    """

    location = models.ForeignKey(Location, on_delete=models.CASCADE, related_name="aliases")
    text = models.CharField(max_length=120)
    normalized = models.CharField(max_length=120, unique=True)
    kind = models.CharField(max_length=10, choices=AliasKind)

    class Meta:
        ordering = ["location_id", "kind", "text"]

    def __str__(self) -> str:
        return self.text
