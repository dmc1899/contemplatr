from __future__ import annotations

from typing import Any


def diarize_transcript(transcript_segments: list[dict[str, Any]], speaker_prefix: str = ">>") -> list[dict[str, Any]]:
    """Create a simple diarized representation of transcript segments.

    This is an initial, lightweight implementation that treats a leading
    ``speaker_prefix`` as a cue for a new speaker turn. In the future, this
    can be replaced by an audio-based diarization pipeline such as pyannote.
    """
    diarized_segments: list[dict[str, Any]] = []
    current_speaker = "SPEAKER_00"
    speaker_index = 0

    for segment in transcript_segments:
        text = str(segment.get("text", "")).strip()
        if not text:
            continue

        if text.startswith(speaker_prefix):
            text = text[len(speaker_prefix) :].lstrip()
            speaker_index += 1
            current_speaker = f"SPEAKER_{speaker_index:02d}"

        diarized_segments.append(
            {
                "text": text,
                "speaker": current_speaker,
                "start": segment.get("start"),
                "duration": segment.get("duration"),
            }
        )

    return diarized_segments
