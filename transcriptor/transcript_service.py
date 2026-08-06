from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api.formatters import JSONFormatter

from diarization_service import diarize_transcript
from storage_layout import resolve_run_dir


def extract_video_id(youtube_url: str) -> str:
    """Extract a YouTube video id from a full URL or short link."""
    parsed = urlparse(youtube_url)

    if parsed.netloc in {"youtube.com", "www.youtube.com", "m.youtube.com"}:
        video_id = parse_qs(parsed.query).get("v", [None])[0]
        if video_id:
            return video_id

    if parsed.netloc in {"youtu.be", "www.youtu.be"}:
        video_id = parsed.path.lstrip("/")
        if video_id:
            return video_id

    raise ValueError(f"Could not extract a YouTube video id from: {youtube_url}")


def fetch_transcript_segments(youtube_url: str) -> tuple[str, list[dict[str, Any]], str, str, bool]:
    """Fetch transcript segments and metadata for a YouTube URL."""
    video_id = extract_video_id(youtube_url)

    try:
        api = YouTubeTranscriptApi()
        transcript = api.fetch(video_id)
    except Exception as exc:  # pragma: no cover - exercised at runtime
        raise RuntimeError(f"Could not retrieve transcript for {youtube_url}: {exc}") from exc

    return (
        video_id,
        transcript.to_raw_data(),
        transcript.language,
        transcript.language_code,
        transcript.is_generated,
    )


def normalize_transcript_text(text: str) -> str:
    """Collapse line breaks and repeated whitespace into single spaces."""
    return re.sub(r"\s+", " ", str(text)).strip()


def build_consolidated_transcript_text(transcript_segments: list[dict[str, Any]]) -> str:
    """Build a natural-language transcript text from transcript segments."""
    paragraphs: list[str] = []
    current_paragraph: list[str] = []

    for segment in transcript_segments:
        text = normalize_transcript_text(segment.get("text", ""))
        if not text:
            continue

        if text.startswith((">>", ">")):
            if current_paragraph:
                paragraphs.append(self_join_segments(current_paragraph))
                current_paragraph = []

            text = re.sub(r"^[>]+", "", text).strip()
            if text:
                current_paragraph = [text]
            continue

        current_paragraph.append(text)

    if current_paragraph:
        paragraphs.append(self_join_segments(current_paragraph))

    return "\n\n".join(paragraphs)


def self_join_segments(parts: list[str]) -> str:
    """Join transcript fragments with spaces where needed, preserving punctuation."""
    if not parts:
        return ""

    result = parts[0]
    for part in parts[1:]:
        if not part:
            continue

        if result.endswith((".", "!", "?", ":", ",", ";", "-")):
            separator = " "
        elif part.startswith((".", "!", "?", ":", ",", ";")):
            separator = ""
        else:
            separator = " "

        result = f"{result}{separator}{part}"

    return result


def write_consolidated_transcript(transcript_segments: list[dict[str, Any]], output_dir: str | Path) -> Path:
    """Write a single consolidated transcription text file next to the exported transcript files."""
    output_path = Path(output_dir) / "transcript-consolidated.txt"
    output_path.write_text(build_consolidated_transcript_text(transcript_segments), encoding="utf-8")
    return output_path


def consolidate_transcript_json(json_path: str | Path, output_path: str | Path | None = None) -> Path:
    """Read a transcript JSON file and write a consolidated text file alongside it."""
    input_path = Path(json_path)
    payload = json.loads(input_path.read_text(encoding="utf-8"))
    transcript_segments = payload.get("transcript", []) if isinstance(payload, dict) else []

    if not isinstance(transcript_segments, list):
        raise ValueError(f"Transcript JSON at {input_path} does not contain a transcript list")

    target_dir = Path(output_path) if output_path is not None else input_path.parent
    target_dir.mkdir(parents=True, exist_ok=True)
    return write_consolidated_transcript(transcript_segments, target_dir)


def save_transcript_from_segments(
    video_id: str,
    transcript_segments: list[dict[str, Any]],
    output_path: str,
    language: str,
    language_code: str,
    is_generated: bool = False,
    diarize: bool = False,
    run_dir: str | Path | None = None,
) -> Path:
    requested_output = Path(output_path or "transcript.txt")
    output_name = requested_output.name or "transcript.txt"
    if diarize and requested_output.suffix.lower() != ".json":
        output_name = f"{requested_output.stem}.json"

    if run_dir is not None:
        output_dir = Path(run_dir) / "transcription"
    else:
        base_directory = requested_output.parent if requested_output.parent != Path("") else Path(".")
        timestamp = datetime.now().strftime("%Y-%m-%dT%H-%M-%S")
        output_dir = base_directory / "resources" / video_id / "transcription" / timestamp
    output_dir.mkdir(parents=True, exist_ok=True)

    output = output_dir / output_name
    if output.suffix.lower() == ".json" or diarize:
        payload = {
            "video_id": video_id,
            "language": language,
            "language_code": language_code,
            "is_generated": is_generated,
            "transcript": transcript_segments,
        }
        if diarize:
            payload["diarized_segments"] = diarize_transcript(transcript_segments)
        output.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    else:
        text = "\n".join(
            segment.get("text", "").strip()
            for segment in transcript_segments
            if segment.get("text", "").strip()
        )
        output.write_text(text, encoding="utf-8")

    write_consolidated_transcript(transcript_segments, output.parent)
    return output


def save_transcript(youtube_url: str, output_path: str, diarize: bool = False, run_dir: str | Path | None = None) -> Path:
    """Retrieve a transcript for a YouTube video and save it to disk.

    Files are stored under an immutable run directory, with a transcript subfolder
    for the requested filename (or transcript.txt when none is supplied).
    """
    video_id, raw_data, language, language_code, is_generated = fetch_transcript_segments(youtube_url)
    return save_transcript_from_segments(
        video_id,
        raw_data,
        output_path,
        language,
        language_code,
        is_generated,
        diarize=diarize,
        run_dir=run_dir,
    )
