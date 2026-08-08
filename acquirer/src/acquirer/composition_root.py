from __future__ import annotations

from acquirer.application.use_cases.acquire_source import AcquireSourceUseCase
from acquirer.configuration import AppSettings, create_application
from acquirer.logging import BoundaryLoggingAspect


class CompositionRoot:
    """Explicit wiring boundary for the application graph."""

    @BoundaryLoggingAspect
    def build_app(self) -> AcquireSourceUseCase:
        return create_application()

    @BoundaryLoggingAspect
    def run_acquire_source(self) -> object:
        app = self.build_app()
        settings = AppSettings.from_env()
        return app.execute(
            source_id=settings.source_id,
            source_type=settings.source_type,
            remote_uri=settings.remote_uri,
            local_uri=settings.local_uri,
        )


def build_app() -> AcquireSourceUseCase:
    """Compatibility wrapper for the composition root."""
    return CompositionRoot().build_app()


def run_acquire_source() -> object:
    """Compatibility wrapper for the composition root."""
    return CompositionRoot().run_acquire_source()
