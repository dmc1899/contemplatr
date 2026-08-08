from __future__ import annotations

from acquirer.domain.models import SourceRecord


class InMemorySourceRepository:
    """Simple in-memory implementation of the source repository port."""

    def __init__(self) -> None:
        self._data: dict[str, SourceRecord] = {}

    def save(self, record: SourceRecord) -> SourceRecord:
        self._data[record.source_id] = record
        return record

    def get_by_id(self, source_id: str) -> SourceRecord | None:
        return self._data.get(source_id)

    def list_all(self) -> list[SourceRecord]:
        return list(self._data.values())
