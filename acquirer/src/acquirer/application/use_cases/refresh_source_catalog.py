from __future__ import annotations

from acquirer.domain.aggregates.source_catalog import SourceCatalog
from acquirer.domain.models import SourceRecord


class RefreshSourceCatalogUseCase:
    """Application use case that refreshes catalog state from source records."""

    def __init__(self, catalog: SourceCatalog):
        self.catalog = catalog

    def execute(self, records: list[SourceRecord]) -> SourceCatalog:
        self.catalog.records = list(records)
        return self.catalog
