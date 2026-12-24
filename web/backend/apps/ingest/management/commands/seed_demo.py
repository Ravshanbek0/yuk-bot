from datetime import UTC, datetime
from time import perf_counter
from typing import Any

from django.core.management.base import BaseCommand, CommandParser
from django.utils import timezone

from apps.geo.services.seed import seed_locations
from apps.ingest.services import expire_loads, ingest_from
from apps.ingest.sources.demo import DemoConfig, DemoSource
from apps.loads.events import announce_resync
from apps.loads.models import DataSource, Load, LoadStatus


def _aware(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


class Command(BaseCommand):
    help = (
        "Fill the database with the deterministic demo dataset. Running it again changes "
        "nothing; use --reset to rebuild it relative to the current time."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        defaults = DemoConfig()
        parser.add_argument("--reset", action="store_true", help="delete all demo loads first")
        parser.add_argument("--seed", type=int, default=defaults.seed)
        parser.add_argument("--days", type=int, default=defaults.days)
        parser.add_argument("--loads-per-day", type=float, default=defaults.loads_per_day)
        parser.add_argument("--now", type=_aware, help="ISO time to build the dataset around")

    def handle(self, *args: Any, **options: Any) -> None:
        started = perf_counter()
        now = options["now"] or timezone.now()
        config = DemoConfig(
            seed=options["seed"], days=options["days"], loads_per_day=options["loads_per_day"]
        )

        seed_locations()
        demo_loads = Load.objects.filter(source=DataSource.DEMO)
        if options["reset"]:
            deleted, _ = demo_loads.delete()
            self.stdout.write(f"Removed {deleted} existing demo loads.")
        elif demo_loads.exists():
            # The dataset is built around "now", so building it again later would add a
            # second, partly overlapping history. Rebuilding is an explicit choice.
            self.stdout.write(
                f"Demo data is already there ({demo_loads.count()} loads). "
                "Run `make reset-demo` to rebuild it around the current time."
            )
            return

        report = ingest_from(DemoSource(config, now), now=now)
        expire_loads(now)
        if options["reset"]:
            # Pages that are open hold loads that no longer exist: tell them to reload.
            announce_resync("demo data rebuilt")

        active = Load.objects.filter(status=LoadStatus.ACTIVE).count()
        self.stdout.write(
            f"Demo data ready in {perf_counter() - started:.1f} s: "
            f"{report.received} posts read, {report.created} loads created, "
            f"{report.duplicates} reposts folded, {report.already_ingested} already present, "
            f"{report.rejected_total} rejected {dict(report.rejected)}. "
            f"Now in the database: {Load.objects.count()} loads, {active} active."
        )
