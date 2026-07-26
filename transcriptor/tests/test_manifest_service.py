import json
from pathlib import Path

from manifest_service import write_manifest


def test_write_manifest_writes_video_specific_json(tmp_path: Path) -> None:
    video_id = "abc123"
    transcript_path = tmp_path / "downloads" / video_id / "transcription" / "2026-01-01T00-00-00" / "transcript.json"
    audio_path = tmp_path / "downloads" / video_id / "audio" / "2026-01-01T00-00-00" / "audio.mp3"

    transcript_path.parent.mkdir(parents=True, exist_ok=True)
    audio_path.parent.mkdir(parents=True, exist_ok=True)
    transcript_path.write_text("{}", encoding="utf-8")
    audio_path.write_text("audio", encoding="utf-8")

    manifest_path = write_manifest(video_id, transcript_path, audio_path, base_dir=tmp_path)

    assert manifest_path.parent.parent.parent.name == "downloads"
    assert manifest_path.parent.parent.name == "abc123"
    assert manifest_path.parent.name == "manifest"
    assert manifest_path.name == "manifest.json"

    payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert payload["video_id"] == "abc123"
    assert payload["transcript_path"].endswith("transcription/2026-01-01T00-00-00/transcript.json")
    assert payload["audio_path"].endswith("audio/2026-01-01T00-00-00/audio.mp3")
