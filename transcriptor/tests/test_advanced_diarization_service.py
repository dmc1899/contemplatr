import importlib
import sys
import types
from pathlib import Path

import numpy as np

from advanced_diarization_service import (
    advanced_diarize_transcript,
    assign_speakers_to_turns,
    detect_speech_turns,
    ensure_wav_available,
    group_speech_turns,
    merge_speaker_turns,
)


def test_detect_speech_turns_returns_separate_turns_for_silent_gaps() -> None:
    sample_rate = 16000
    frame_duration = 0.1
    # 0.5s of silence, 0.5s of speech, 0.6s of silence, 0.5s of speech
    waveform = np.concatenate(
        [
            np.zeros(int(sample_rate * 0.5), dtype=np.float32),
            np.ones(int(sample_rate * 0.5), dtype=np.float32) * 0.1,
            np.zeros(int(sample_rate * 0.6), dtype=np.float32),
            np.ones(int(sample_rate * 0.5), dtype=np.float32) * 0.1,
        ]
    )

    turns = detect_speech_turns(waveform, sample_rate, frame_duration=frame_duration, min_silence_duration=0.3)

    assert len(turns) == 2
    assert turns[0][0] >= 0.4
    assert turns[1][0] >= 1.0


def test_assign_speakers_to_turns_uses_turn_boundaries() -> None:
    transcript_segments = [
        {"text": "Speaker one", "start": 0.0, "duration": 1.0},
        {"text": "Speaker two", "start": 2.0, "duration": 1.0},
    ]
    speech_turns = [(0.0, 1.5), (1.8, 3.2)]

    diarized = assign_speakers_to_turns(transcript_segments, speech_turns)

    assert diarized[0]["speaker"] == "SPEAKER_00"
    assert diarized[1]["speaker"] == "SPEAKER_01"
    assert diarized[0]["text"] == "Speaker one"
    assert diarized[1]["text"] == "Speaker two"


def test_assign_speakers_to_turns_defaults_to_single_speaker_when_there_are_no_turns() -> None:
    transcript_segments = [
        {"text": "One line", "start": 0.0, "duration": 1.0},
        {"text": "Another line", "start": 1.0, "duration": 1.0},
    ]

    diarized = assign_speakers_to_turns(transcript_segments, [])

    assert [segment["speaker"] for segment in diarized] == ["SPEAKER_00", "SPEAKER_00"]


def test_group_speech_turns_merges_close_turns() -> None:
    turns = [(0.0, 1.0), (1.5, 2.0), (4.0, 4.5), (5.0, 5.5)]

    grouped = group_speech_turns(turns, max_speaker_gap=0.6)

    assert grouped == [(0.0, 2.0), (4.0, 5.5)]


def test_ensure_wav_available_uses_cached_file(tmp_path: Path, monkeypatch) -> None:
    audio_file = tmp_path / "audio.mp3"
    audio_file.write_bytes(b"FAKE MP3")
    ffmpeg_path = tmp_path / "ffmpeg"
    ffmpeg_path.write_text("")

    monkeypatch.setattr("advanced_diarization_service.shutil.which", lambda _: str(ffmpeg_path))

    run_calls: list[list[str]] = []

    def fake_run(cmd, check, stdout, stderr):
        run_calls.append(cmd)
        output_path = Path(cmd[-1])
        output_path.write_bytes(b"WAV DATA")

    monkeypatch.setattr("advanced_diarization_service.subprocess.run", fake_run)

    wav_path = ensure_wav_available(audio_file)
    assert wav_path == audio_file.with_suffix(".wav")
    assert wav_path.read_bytes() == b"WAV DATA"
    assert len(run_calls) == 1

    wav_path2 = ensure_wav_available(audio_file)
    assert wav_path2 == wav_path
    assert len(run_calls) == 1


def test_advanced_diarize_transcript_uses_pyannote_when_available(tmp_path: Path, monkeypatch) -> None:
    audio_file = tmp_path / "audio.mp3"
    audio_file.write_bytes(b"FAKE MP3")

    transcript_segments = [
        {"text": "Hello there", "start": 0.0, "duration": 1.0},
        {"text": "General Kenobi", "start": 2.0, "duration": 1.0},
    ]

    class FakeSegment:
        def __init__(self, start: float, end: float, label: str) -> None:
            self.start = start
            self.end = end
            self.label = label

    class FakePipeline:
        def __call__(self, audio_path: Path):
            assert audio_path == audio_file.with_suffix(".wav")
            return [FakeSegment(0.0, 1.0, "SPEAKER_00"), FakeSegment(2.0, 3.0, "SPEAKER_01")]

    monkeypatch.setattr("advanced_diarization_service.ensure_wav_available", lambda _: audio_file.with_suffix(".wav"))
    monkeypatch.setattr("advanced_diarization_service._read_mono_waveform", lambda _: (np.zeros(16000, dtype=np.float32), 16000))
    monkeypatch.setattr("advanced_diarization_service._load_pyannote_pipeline", lambda: FakePipeline())

    diarized = advanced_diarize_transcript(audio_file, transcript_segments)

    assert [segment["speaker"] for segment in diarized] == ["SPEAKER_00", "SPEAKER_01"]


def test_merge_speaker_turns_reduces_fragile_speaker_count() -> None:
    turns = [
        (0.0, 0.2, "SPEAKER_00"),
        (0.25, 0.45, "SPEAKER_01"),
        (0.8, 1.2, "SPEAKER_02"),
    ]

    merged = merge_speaker_turns(turns, max_speaker_gap=0.3)

    assert merged == [(0.0, 0.45, "SPEAKER_00"), (0.8, 1.2, "SPEAKER_02")]


def test_patch_torchaudio_compatibility_adds_missing_list_audio_backends(monkeypatch) -> None:
    fake_torchaudio = types.ModuleType("torchaudio")
    fake_torchaudio.__dict__.pop("list_audio_backends", None)

    monkeypatch.setitem(sys.modules, "torchaudio", fake_torchaudio)
    import advanced_diarization_service as diarization_service

    diarization_service._patch_torchaudio_compatibility()

    assert hasattr(fake_torchaudio, "list_audio_backends")
    assert fake_torchaudio.list_audio_backends() == ["ffmpeg"]
