from apps.ingest.sources.base import LoadSource
from apps.ingest.sources.demo import DemoSource


def get_source(name: str) -> LoadSource:
    """The source for a DATA_SOURCE value. Only "demo" exists in this version."""
    if name == DemoSource.name:
        return DemoSource()
    raise ValueError(f"No data source named {name!r}")
