from collections import Counter

import pytest
from django.db import IntegrityError, transaction

from apps.geo.models import Location, LocationAlias, LocationKind, Region
from apps.geo.normalize import normalize_name
from apps.geo.services.seed import SeedReport, load_document, seed_locations


def test_seed_loads_everything_in_the_file(locations: SeedReport) -> None:
    document = load_document()

    assert locations.regions == len(document["regions"]) == Region.objects.count()
    assert locations.locations == len(document["locations"]) == Location.objects.count()
    assert locations.aliases == sum(len(row["aliases"]) for row in document["locations"])
    assert LocationAlias.objects.count() == locations.aliases


@pytest.mark.django_db
def test_seed_is_idempotent(locations: SeedReport) -> None:
    ids_before = dict(Location.objects.values_list("slug", "pk"))

    again = seed_locations()

    assert again == locations
    assert dict(Location.objects.values_list("slug", "pk")) == ids_before
    assert LocationAlias.objects.count() == locations.aliases


@pytest.mark.usefixtures("locations")
def test_seed_removes_an_alias_that_is_no_longer_in_the_file() -> None:
    tashkent = Location.objects.get(slug="tashkent")
    LocationAlias.objects.create(
        location=tashkent, text="Old Name", normalized="old name", kind="variant"
    )

    seed_locations()

    assert not LocationAlias.objects.filter(normalized="old name").exists()


@pytest.mark.usefixtures("locations")
def test_an_alias_belongs_to_exactly_one_place() -> None:
    other = Location.objects.exclude(slug="tashkent").first()
    assert other is not None

    with pytest.raises(IntegrityError), transaction.atomic():
        LocationAlias.objects.create(
            location=other, text="Toshkent", normalized="toshkent", kind="variant"
        )


def test_no_alias_in_the_file_collides_after_normalising() -> None:
    keys = Counter(
        normalize_name(alias["text"])
        for row in load_document()["locations"]
        for alias in row["aliases"]
    )

    assert [key for key, count in keys.items() if count > 1] == []


@pytest.mark.usefixtures("locations")
def test_every_place_has_a_name_in_three_languages_and_both_uzbek_scripts() -> None:
    for location in Location.objects.prefetch_related("aliases"):
        assert location.name_uz
        assert location.name_ru
        assert location.name_en
        kinds = {alias.kind for alias in location.aliases.all()}
        assert {"uz_latn", "uz_cyrl"} <= kinds, location.slug


@pytest.mark.usefixtures("locations")
def test_domestic_places_have_a_region_and_foreign_places_do_not() -> None:
    assert not Location.objects.filter(kind=LocationKind.FOREIGN, region__isnull=False).exists()
    assert (
        not Location.objects.exclude(kind=LocationKind.FOREIGN).filter(region__isnull=True).exists()
    )


@pytest.mark.usefixtures("locations")
def test_domestic_coordinates_lie_inside_uzbekistan() -> None:
    for location in Location.objects.exclude(kind=LocationKind.FOREIGN):
        assert 37.0 <= location.latitude <= 45.7, location.slug
        assert 55.9 <= location.longitude <= 73.2, location.slug


@pytest.mark.usefixtures("locations")
def test_the_database_refuses_coordinates_off_the_planet() -> None:
    tashkent = Location.objects.get(slug="tashkent")
    tashkent.latitude = 91.0

    with pytest.raises(IntegrityError), transaction.atomic():
        tashkent.save()
