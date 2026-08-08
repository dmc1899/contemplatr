from __future__ import annotations

from acquirer.composition_root import CompositionRoot
from acquirer.configuration import AppSettings
from acquirer.logging import BoundaryLoggingAspect


@BoundaryLoggingAspect
def acquire_source_entrypoint(*, settings: AppSettings | None = None):
    """Entry point for running the source acquisition use case from config."""
    app_settings = settings or AppSettings.from_env()
    app = CompositionRoot().build_app()
    return app.execute(
        source_id=app_settings.source_id,
        source_type=app_settings.source_type,
        remote_uri=app_settings.remote_uri,
        local_uri=app_settings.local_uri,
    )
