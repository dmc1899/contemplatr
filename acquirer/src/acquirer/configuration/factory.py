from __future__ import annotations

import logging

from acquirer.adapters.persistence.in_memory_repository import InMemorySourceRepository
from acquirer.application.ports.downloader import Downloader
from acquirer.application.ports.source_repository import SourceRepository
from acquirer.application.ports.storage import Storage
from acquirer.application.use_cases.acquire_source import AcquireSourceUseCase
from acquirer.logging import BoundaryLoggingAspect

logger = logging.getLogger(__name__)


@BoundaryLoggingAspect
def create_application(
    repository: SourceRepository | None = None,
    downloader: Downloader | None = None,
    storage: Storage | None = None,
) -> AcquireSourceUseCase:
    """Compose the application by wiring infrastructure adapters into the use case."""
    repo = repository or InMemorySourceRepository()
    downloader_impl = downloader or _NoOpDownloader()
    storage_impl = storage or _NoOpStorage()

    return AcquireSourceUseCase(
        repository=repo,
        downloader=downloader_impl,
        storage=storage_impl,
    )


class _NoOpDownloader:
    def download(self, remote_uri: str, destination: str) -> str:
        logger.debug("No-op downloader used for remote_uri=%s destination=%s", remote_uri, destination)
        return destination


class _NoOpStorage:
    def save_bytes(self, path: str, content: bytes) -> str:
        logger.debug("No-op storage save_bytes path=%s bytes=%d", path, len(content))
        return path

    def save_text(self, path: str, text: str) -> str:
        logger.debug("No-op storage save_text path=%s length=%d", path, len(text))
        return path
