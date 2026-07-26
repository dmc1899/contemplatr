import json
from pathlib import Path

import pytest

from transcript_service import consolidate_transcript_json, extract_video_id, save_transcript


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://www.youtube.com/watch?v=dQw4w9WgXcQ", "dQw4w9WgXcQ"),
        ("https://youtu.be/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
    ],
)
def test_extract_video_id(url: str, expected: str) -> None:
    assert extract_video_id(url) == expected


def test_extract_video_id_rejects_invalid_url() -> None:
    with pytest.raises(ValueError):
        extract_video_id("https://example.com/watch?v=dQw4w9WgXcQ")


def test_save_transcript_writes_text_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeTranscriptSnippet:
        def __init__(self, text: str) -> None:
            self.text = text

    class FakeTranscript:
        def __init__(self) -> None:
            self.language = "English"
            self.language_code = "en"
            self.is_generated = False
            self._snippets = [FakeTranscriptSnippet("Hello world"), FakeTranscriptSnippet("Second line")]

        def to_raw_data(self):
            return [{"text": snippet.text} for snippet in self._snippets]

    class FakeApi:
        def fetch(self, video_id: str) -> FakeTranscript:
            assert video_id == "dQw4w9WgXcQ"
            return FakeTranscript()

    monkeypatch.setattr("transcript_service.YouTubeTranscriptApi", lambda: FakeApi())

    output_path = tmp_path / "transcript.txt"
    saved_path = save_transcript("https://www.youtube.com/watch?v=dQw4w9WgXcQ", str(output_path))

    assert saved_path.parent.parent.parent.parent.name == "downloads"
    assert saved_path.parent.parent.parent.name == "dQw4w9WgXcQ"
    assert saved_path.parent.parent.name == "transcription"
    assert saved_path.name == "transcript.txt"
    assert saved_path.read_text(encoding="utf-8") == "Hello world\nSecond line"


def test_save_transcript_can_use_a_shared_run_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeTranscriptSnippet:
        def __init__(self, text: str) -> None:
            self.text = text

    class FakeTranscript:
        def __init__(self) -> None:
            self.language = "English"
            self.language_code = "en"
            self.is_generated = False
            self._snippets = [FakeTranscriptSnippet("Hello world")]

        def to_raw_data(self):
            return [{"text": snippet.text} for snippet in self._snippets]

    class FakeApi:
        def fetch(self, video_id: str) -> FakeTranscript:
            assert video_id == "dQw4w9WgXcQ"
            return FakeTranscript()

    monkeypatch.setattr("transcript_service.YouTubeTranscriptApi", lambda: FakeApi())

    run_dir = tmp_path / "downloads" / "dQw4w9WgXcQ" / "runs" / "2026-07-26T12-00-00"
    saved_path = save_transcript(
        "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        str(tmp_path / "transcript.txt"),
        run_dir=run_dir,
    )

    assert saved_path.parent == run_dir / "transcription"
    assert saved_path.parent.parent == run_dir


def test_save_transcript_writes_json_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeTranscriptSnippet:
        def __init__(self, text: str) -> None:
            self.text = text

    class FakeTranscript:
        def __init__(self) -> None:
            self.language = "English"
            self.language_code = "en"
            self.is_generated = False
            self._snippets = [FakeTranscriptSnippet("Hello world")]

        def to_raw_data(self):
            return [{"text": snippet.text} for snippet in self._snippets]

    class FakeApi:
        def fetch(self, video_id: str) -> FakeTranscript:
            assert video_id == "dQw4w9WgXcQ"
            return FakeTranscript()

    monkeypatch.setattr("transcript_service.YouTubeTranscriptApi", lambda: FakeApi())

    output_path = tmp_path / "transcript.json"
    saved_path = save_transcript("https://www.youtube.com/watch?v=dQw4w9WgXcQ", str(output_path))

    assert saved_path.parent.parent.parent.parent.name == "downloads"
    assert saved_path.parent.parent.parent.name == "dQw4w9WgXcQ"
    assert saved_path.parent.parent.name == "transcription"
    assert saved_path.name == "transcript.json"
    payload = saved_path.read_text(encoding="utf-8")
    assert '"video_id": "dQw4w9WgXcQ"' in payload
    assert '"language": "English"' in payload
    assert '"transcript"' in payload


def test_save_transcript_can_emit_diarized_json(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeTranscriptSnippet:
        def __init__(self, text: str) -> None:
            self.text = text

    class FakeTranscript:
        def __init__(self) -> None:
            self.language = "English"
            self.language_code = "en"
            self.is_generated = False
            self._snippets = [FakeTranscriptSnippet("Hello world"), FakeTranscriptSnippet(">> Second speaker")]

        def to_raw_data(self):
            return [{"text": snippet.text} for snippet in self._snippets]

    class FakeApi:
        def fetch(self, video_id: str) -> FakeTranscript:
            assert video_id == "dQw4w9WgXcQ"
            return FakeTranscript()

    monkeypatch.setattr("transcript_service.YouTubeTranscriptApi", lambda: FakeApi())

    output_path = tmp_path / "transcript.txt"
    saved_path = save_transcript("https://www.youtube.com/watch?v=dQw4w9WgXcQ", str(output_path), diarize=True)

    assert saved_path.name == "transcript.json"
    payload = json.loads(saved_path.read_text(encoding="utf-8"))
    assert payload["diarized_segments"][0]["speaker"] == "SPEAKER_00"
    assert payload["diarized_segments"][1]["speaker"] == "SPEAKER_01"
    assert payload["diarized_segments"][1]["text"] == "Second speaker"


def test_consolidate_transcript_json_writes_text_file(tmp_path: Path) -> None:
    source_path = tmp_path / "transcript.json"
    source_path.write_text(
        json.dumps(
            {
                "transcript": [
                    {"text": "Hello"},
                    {"text": "world"},
                    {"text": ">> New speaker"},
                    {"text": "Another line"},
                ]
            }
        ),
        encoding="utf-8",
    )

    consolidated_path = consolidate_transcript_json(source_path)

    assert consolidated_path.name == "transcript-consolidated.txt"
    assert consolidated_path.parent == source_path.parent
    assert consolidated_path.read_text(encoding="utf-8") == "Hello world\n\nNew speaker Another line"


def test_consolidate_transcript_json_collapses_embedded_newlines(tmp_path: Path) -> None:
    source_path = tmp_path / "transcript.json"
    source_path.write_text(
        json.dumps(
            {
                "transcript": [
                    {"text": "Hello\nworld"},
                    {"text": ">> New speaker"},
                    {"text": "Another\nline"},
                ]
            }
        ),
        encoding="utf-8",
    )

    consolidated_path = consolidate_transcript_json(source_path)

    assert consolidated_path.read_text(encoding="utf-8") == "Hello world\n\nNew speaker Another line"
