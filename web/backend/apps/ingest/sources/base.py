from collections.abc import Iterator
from typing import Protocol

from apps.ingest.types import SourceLoad


class LoadSource(Protocol):
    """Anything that can supply loads to ingestion.

    `DemoSource` is the only implementation in this version. A real source (see
    docs/REAL_DATA.md) implements the same two members and nothing else changes.
    """

    # Stored in Load.source, so it must be one of apps.loads.models.DataSource.
    name: str

    def fetch(self) -> Iterator[SourceLoad]:
        """Yield validated loads, oldest first."""
        ...
