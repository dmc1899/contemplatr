from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

DEFAULT_PYANNOTE_MODEL = os.environ.get("PYANNOTE_MODEL", "pyannote/speaker-diarization-community-1")


def _patch_torchaudio_compatibility() -> None:
    """Provide a small compatibility shim for older torchaudio APIs used by pyannote."""
    try:
        import torchaudio
    except Exception:
        return

    if hasattr(torchaudio, "list_audio_backends"):
        return

    def _list_audio_backends() -> list[str]:
        return ["ffmpeg"]

    torchaudio.list_audio_backends = _list_audio_backends


def _ensure_ffmpeg_available() -> str:
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        raise RuntimeError("Advanced diarization requires ffmpeg to convert audio for analysis.")
    return ffmpeg


def _wav_path_for_audio(audio_path: Path) -> Path:
    return audio_path.with_suffix(".wav")


def _convert_audio_to_wav(audio_path: Path, output_wav: Path) -> Path:
    ffmpeg = _ensure_ffmpeg_available()
    output_wav.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-i",
            str(audio_path),
            "-ac",
            "1",
            "-ar",
            "16000",
            str(output_wav),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return output_wav


def ensure_wav_available(audio_path: Path) -> Path:
    wav_path = _wav_path_for_audio(audio_path)
    if wav_path.exists():
        return wav_path
    return _convert_audio_to_wav(audio_path, wav_path)


def _read_mono_waveform(wav_path: Path) -> tuple[np.ndarray, int]:
    waveform, sample_rate = sf.read(str(wav_path), dtype="float32")
    if waveform.ndim > 1:
        waveform = np.mean(waveform, axis=1)
    return waveform, sample_rate


def _load_pyannote_pipeline() -> Any | None:
    """Load the pyannote diarization pipeline when the dependency is available."""
    _patch_torchaudio_compatibility()
    try:
        from pyannote.audio import Pipeline
    except Exception:
        return None

    auth_token = os.environ.get("HF_TOKEN") or os.environ.get("HUGGINGFACE_HUB_TOKEN")
    kwargs: dict[str, str] = {}
    if auth_token:
        kwargs["use_auth_token"] = auth_token

    try:
        return Pipeline.from_pretrained(DEFAULT_PYANNOTE_MODEL, **kwargs)
    except Exception:
        return None


def _extract_pyannote_speaker_turns(audio_path: Path) -> list[tuple[float, float, str]] | None:
    """Use pyannote to produce speaker turns for an audio file if available."""
    pipeline = _load_pyannote_pipeline()
    if pipeline is None:
        return None

    try:
        annotation = pipeline(audio_path)
    except Exception:
        return None

    turn_segments: list[tuple[float, float, str]] = []
    track_items = annotation.itertracks(yield_label=True) if hasattr(annotation, "itertracks") else annotation
    for item in track_items:
        if isinstance(item, tuple) and len(item) == 3:
            speech_turn, _, speaker = item
        elif hasattr(item, "start") and hasattr(item, "end") and hasattr(item, "label"):
            speech_turn = item
            speaker = item.label
        else:
            continue

        start = float(speech_turn.start)
        end = float(speech_turn.end)
        if end <= start:
            continue
        speaker_name = str(speaker).strip() or f"SPEAKER_{len(turn_segments):02d}"
        turn_segments.append((start, end, speaker_name))

    return turn_segments


def merge_speaker_turns(speaker_turns: list[tuple[float, float, str]], max_speaker_gap: float = 1.0) -> list[tuple[float, float, str]]:
    """Merge adjacent pyannote turns that are separated by only a short gap."""
    if not speaker_turns:
        return []

    merged_turns: list[list[float | str]] = []
    for start, end, label in speaker_turns:
        if not merged_turns:
            merged_turns.append([float(start), float(end), str(label)])
            continue

        previous_start, previous_end, previous_label = merged_turns[-1]
        if float(start) - float(previous_end) <= max_speaker_gap:
            merged_turns[-1][1] = max(float(previous_end), float(end))
            merged_turns[-1][2] = previous_label
        else:
            merged_turns.append([float(start), float(end), str(label)])

    return [(float(start), float(end), str(label)) for start, end, label in merged_turns]


def assign_speakers_from_pyannote_turns(
    transcript_segments: list[dict[str, Any]],
    speaker_turns: list[tuple[float, float, str]],
    max_speaker_gap: float = 0.3,
) -> list[dict[str, Any]]:
    """Assign transcript segments to speaker labels derived from pyannote turns."""
    if not speaker_turns:
        return assign_speakers_to_turns(transcript_segments, [])

    merged_turns = merge_speaker_turns(speaker_turns, max_speaker_gap=max_speaker_gap)
    diarized_segments: list[dict[str, Any]] = []
    for segment in transcript_segments:
        text = str(segment.get("text", "")).strip()
        if not text:
            continue

        start = float(segment.get("start", 0.0))
        duration = float(segment.get("duration", 0.0))
        midpoint = start + duration / 2.0
        speaker_name = "SPEAKER_00"

        for index, (turn_start, turn_end, _turn_speaker) in enumerate(merged_turns):
            if turn_start <= midpoint < turn_end:
                speaker_name = f"SPEAKER_{index:02d}"
                break
            if midpoint >= turn_end:
                speaker_name = f"SPEAKER_{index:02d}"

        diarized_segments.append(
            {
                "text": text,
                "speaker": speaker_name,
                "start": start,
                "duration": duration,
            }
        )

    return diarized_segments


def detect_speech_turns(
    waveform: np.ndarray,
    sample_rate: int,
    frame_duration: float = 0.1,
    min_silence_duration: float = 0.8,
) -> list[tuple[float, float]]:
    """Detect likely speech turns based on audio energy and silence gaps."""
    if waveform.size == 0:
        return []

    frame_length = max(1, int(sample_rate * frame_duration))
    frames = np.array(
        [waveform[i : i + frame_length] for i in range(0, len(waveform), frame_length)],
        dtype=object,
    )
    energies = np.array([float(np.maximum(np.sqrt(np.mean(np.square(frame))), 0.0)) for frame in frames])
    if energies.size == 0:
        return []

    peak_energy = float(np.max(energies))
    threshold = max(peak_energy * 0.15, np.percentile(energies, 50) * 0.5, 1e-5)
    active = energies >= threshold

    max_gap_frames = max(1, int(min_silence_duration / frame_duration))
    gap_start = None
    for index, active_frame in enumerate(active):
        if not active_frame:
            if gap_start is None:
                gap_start = index
        elif gap_start is not None:
            gap_length = index - gap_start
            if gap_length <= max_gap_frames:
                active[gap_start:index] = True
            gap_start = None
    if gap_start is not None and len(active) - gap_start <= max_gap_frames:
        active[gap_start:] = True

    speech_turns: list[tuple[float, float]] = []
    turn_start = None
    for index, active_frame in enumerate(active):
        timestamp = index * frame_duration
        if active_frame and turn_start is None:
            turn_start = timestamp
        elif not active_frame and turn_start is not None:
            speech_turns.append((turn_start, timestamp))
            turn_start = None
    if turn_start is not None:
        speech_turns.append((turn_start, len(active) * frame_duration))

    return speech_turns


def group_speech_turns(speech_turns: list[tuple[float, float]], max_speaker_gap: float = 1.0) -> list[tuple[float, float]]:
    """Group nearby speech turns into broader speaker turns based on silence gaps."""
    if not speech_turns:
        return []

    grouped_turns = [speech_turns[0]]
    for start, end in speech_turns[1:]:
        previous_start, previous_end = grouped_turns[-1]
        if start - previous_end <= max_speaker_gap:
            grouped_turns[-1] = (previous_start, end)
        else:
            grouped_turns.append((start, end))

    return grouped_turns


def assign_speakers_to_turns(
    transcript_segments: list[dict[str, Any]],
    speech_turns: list[tuple[float, float]],
) -> list[dict[str, Any]]:
    """Assign speaker labels to transcript segments based on speech turn boundaries."""
    if not speech_turns:
        return [
            {
                "text": segment.get("text", ""),
                "speaker": "SPEAKER_00",
                "start": segment.get("start"),
                "duration": segment.get("duration"),
            }
            for segment in transcript_segments
            if str(segment.get("text", "")).strip()
        ]

    diarized_segments: list[dict[str, Any]] = []
    for segment in transcript_segments:
        text = str(segment.get("text", "")).strip()
        if not text:
            continue

        start = float(segment.get("start", 0.0))
        duration = float(segment.get("duration", 0.0))
        midpoint = start + duration / 2.0
        speaker_index = 0
        for index, (turn_start, turn_end) in enumerate(speech_turns):
            if turn_start <= midpoint < turn_end:
                speaker_index = index
                break
            if midpoint >= turn_end:
                speaker_index = index

        diarized_segments.append(
            {
                "text": text,
                "speaker": f"SPEAKER_{speaker_index:02d}",
                "start": start,
                "duration": duration,
            }
        )

    return diarized_segments


def advanced_diarize_transcript(
    audio_path: str | Path,
    transcript_segments: list[dict[str, Any]],
    max_speaker_gap: float = 0.3,
    min_silence_duration: float = 0.8,
    frame_duration: float = 0.1,
    use_pyannote: bool = True,
) -> list[dict[str, Any]]:
    """Produce an audio-aware diarization result from spoken transcript segments."""
    audio_file = Path(audio_path)
    if not audio_file.exists():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    wav_path = ensure_wav_available(audio_file)
    if use_pyannote:
        pyannote_turns = _extract_pyannote_speaker_turns(wav_path)
        if pyannote_turns:
            return assign_speakers_from_pyannote_turns(transcript_segments, pyannote_turns, max_speaker_gap=max_speaker_gap)

    waveform, sample_rate = _read_mono_waveform(wav_path)
    speech_turns = detect_speech_turns(
        waveform,
        sample_rate,
        frame_duration=frame_duration,
        min_silence_duration=min_silence_duration,
    )
    speaker_turns = group_speech_turns(speech_turns, max_speaker_gap=max_speaker_gap)
    return assign_speakers_to_turns(transcript_segments, speaker_turns)
