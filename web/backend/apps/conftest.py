import pytest

from apps.geo.services.seed import SeedReport, seed_locations


@pytest.fixture
def locations(db: None) -> SeedReport:
    """The seeded places and aliases. Rolled back with each test's transaction."""
    return seed_locations()
