from __future__ import annotations

from datetime import datetime
from pathlib import Path


def resolve_run_dir(base_dir: str | Path | None, video_id: str, run_id: str | None = None) -> Path:
    """Return the immutable run directory for a video's artifacts."""
    base_path = Path(base_dir or ".")
    effective_run_id = run_id or datetime.now().strftime("%Y-%m-%dT%H-%M-%S")
    return base_path / "resources" / video_id / "runs" / effective_run_id
