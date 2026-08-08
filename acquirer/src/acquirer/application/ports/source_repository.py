from __future__ import annotations

from typing import Protocol

from acquirer.domain.models import SourceRecord


class SourceRepository(Protocol):
    """Persistence port for source records."""

    def save(self, record: SourceRecord) -> SourceRecord:
        ...

    def get_by_id(self, source_id: str) -> SourceRecord | None:
        ...
