from pathlib import Path

import pytest

from audio_service import download_audio


class FakeYtDlp:
    last_options: dict | None = None

    class YoutubeDL:
        def __init__(self, options: dict) -> None:
            self.options = options
            FakeYtDlp.last_options = options

        def __enter__(self) -> "FakeYtDlp.YoutubeDL":
            return self

        def __exit__(self, exc_type, exc, tb) -> None:
            return None

        def extract_info(self, url: str, download: bool) -> dict:
            assert url == "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
            assert download is True
            output_path = Path(self.options["outtmpl"]).with_suffix(".mp3")
            output_path.write_bytes(b"fake audio")
            return {"title": "test video"}


def test_download_audio_writes_to_video_specific_audio_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("audio_service.yt_dlp", FakeYtDlp)

    output_path = tmp_path / "audio.mp3"
    saved_path = download_audio("https://www.youtube.com/watch?v=dQw4w9WgXcQ", str(output_path))

    assert saved_path.parent.parent.parent.parent.name == "downloads"
    assert saved_path.parent.parent.parent.name == "dQw4w9WgXcQ"
    assert saved_path.parent.parent.name == "audio"
    assert saved_path.name == "audio.mp3"
    assert saved_path.read_bytes() == b"fake audio"
    assert FakeYtDlp.last_options["extractor_args"]["youtube"]["player_client"] == ["android"]


def test_download_audio_can_use_a_shared_run_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("audio_service.yt_dlp", FakeYtDlp)

    run_dir = tmp_path / "downloads" / "dQw4w9WgXcQ" / "runs" / "2026-07-26T12-00-00"
    saved_path = download_audio(
        "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        str(tmp_path / "audio.mp3"),
        run_dir=run_dir,
    )

    assert saved_path.parent == run_dir / "audio"
    assert saved_path.parent.parent == run_dir
