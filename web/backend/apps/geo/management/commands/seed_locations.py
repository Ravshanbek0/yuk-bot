from typing import Any

from django.core.management.base import BaseCommand

from apps.geo.services.seed import seed_locations


class Command(BaseCommand):
    help = "Load regions, places and aliases from apps/geo/data/locations.json (idempotent)."

    def handle(self, *args: Any, **options: Any) -> None:
        report = seed_locations()
        self.stdout.write(
            f"Locations ready: {report.regions} regions, {report.locations} places, "
            f"{report.aliases} aliases."
        )
