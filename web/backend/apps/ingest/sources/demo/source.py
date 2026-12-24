from collections.abc import Iterator
from datetime import datetime

from django.utils import timezone

from apps.ingest.sources.demo.generator import DemoConfig, DemoGenerator
from apps.ingest.types import SourceLoad


class DemoSource:
    """The only data source in this version: synthetic posts, relative to `now`."""

    name = "demo"

    def __init__(self, config: DemoConfig | None = None, now: datetime | None = None) -> None:
        self.config = config or DemoConfig()
        self.now = now or timezone.now()

    def fetch(self) -> Iterator[SourceLoad]:
        return iter(DemoGenerator(self.config, self.now).loads())
