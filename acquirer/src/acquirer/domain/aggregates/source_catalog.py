from __future__ import annotations

from dataclasses import dataclass, field

from acquirer.domain.models import SourceRecord


@dataclass
class SourceCatalog:
    """Aggregate for organizing domain-level source records."""

    records: list[SourceRecord] = field(default_factory=list)

    def add(self, record: SourceRecord) -> None:
        self.records.append(record)

    def get_by_id(self, source_id: str) -> SourceRecord | None:
        for record in self.records:
            if record.source_id == source_id:
                return record
        return None
