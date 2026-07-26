from __future__ import annotations

import json
import json
from pathlib import Path
from typing import Any


def write_manifest(
    video_id: str,
    transcript_path: str | Path,
    audio_path: str | Path | None,
    advanced_transcript_path: str | Path | None = None,
    base_dir: str | Path | None = None,
    run_dir: str | Path | None = None,
) -> Path:
    """Write a manifest JSON file for a video under the active run directory."""
    base = Path(base_dir or ".")
    if run_dir is not None:
        manifest_dir = Path(run_dir)
    else:
        manifest_dir = base / "downloads" / video_id / "manifest"
    manifest_dir.mkdir(parents=True, exist_ok=True)

    manifest_path = manifest_dir / "manifest.json"
    payload: dict[str, Any] = {
        "video_id": video_id,
        "transcript_path": str(Path(transcript_path).relative_to(base)) if str(transcript_path).startswith(str(base)) else str(transcript_path),
        "audio_path": str(Path(audio_path).relative_to(base)) if audio_path is not None and str(Path(audio_path)).startswith(str(base)) else (str(audio_path) if audio_path is not None else None),
    }
    if advanced_transcript_path is not None:
        payload["advanced_transcript_path"] = (
            str(Path(advanced_transcript_path).relative_to(base))
            if str(Path(advanced_transcript_path)).startswith(str(base))
            else str(advanced_transcript_path)
        )
    manifest_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return manifest_path
