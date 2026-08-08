from __future__ import annotations

import logging

from acquirer.application.ports.downloader import Downloader
from acquirer.application.ports.source_repository import SourceRepository
from acquirer.application.ports.storage import Storage
from acquirer.domain.models import SourceRecord, SourceType
from acquirer.domain.services.acquisition_priority import determine_acquisition_plan
from acquirer.logging import BoundaryLoggingAspect

logger = logging.getLogger(__name__)


class AcquireSourceUseCase:
    """Application use case for acquiring and recording a source."""

    def __init__(
        self,
        repository: SourceRepository,
        downloader: Downloader,
        storage: Storage,
    ) -> None:
        self.repository = repository
        self.downloader = downloader
        self.storage = storage

    @BoundaryLoggingAspect
    def execute(
        self,
        *,
        source_id: str,
        source_type: SourceType,
        remote_uri: str,
        local_uri: str,
    ) -> SourceRecord:
        source = SourceRecord(
            source_id=source_id,
            source_type=source_type,
            remote_uri=remote_uri,
            local_uri=local_uri,
            status="pending",
        )

        available = ["transcript", "audio", "video"]
        plan = determine_acquisition_plan(available)
        source.metadata["acquisition_plan"] = plan
        logger.info(
            "Acquisition planned for source_id=%s plan=%s",
            source_id,
            plan,
        )

        downloaded_path = self.downloader.download(remote_uri, local_uri)
        source.metadata["downloaded_path"] = downloaded_path
        source.metadata["stored_path"] = local_uri
        logger.info(
            "Downloaded source_id=%s remote_uri=%s to=%s",
            source_id,
            remote_uri,
            downloaded_path,
        )

        self.storage.save_text(local_uri, downloaded_path)
        logger.debug("Persisted acquisition metadata for source_id=%s path=%s", source_id, local_uri)
        return self.repository.save(source)
