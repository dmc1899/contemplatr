from acquirer.domain.aggregates.source_catalog import SourceCatalog
from acquirer.domain.models import SourceRecord, SourceType


def test_source_catalog_tracks_records_by_id() -> None:
    catalog = SourceCatalog()
    source = SourceRecord(
        source_id="src-123",
        source_type=SourceType.IMAGE,
        remote_uri="https://example.com/image.jpg",
        local_uri="/tmp/image.jpg",
    )

    catalog.add(source)

    assert catalog.get_by_id("src-123") == source
    assert catalog.get_by_id("missing") is None
