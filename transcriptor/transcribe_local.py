"""Transcribe and diarise a local audio file using whisperx + pyannote."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import torch

# Patch torchaudio before whisperx/pyannote resolve missing APIs removed in 2.x
try:
    import dataclasses
    import torchaudio
    if not hasattr(torchaudio, "list_audio_backends"):
        torchaudio.list_audio_backends = lambda: ["ffmpeg"]
    if not hasattr(torchaudio, "AudioMetaData"):
        @dataclasses.dataclass
        class _AudioMetaData:
            sample_rate: int = 0
            num_frames: int = 0
            num_channels: int = 0
            bits_per_sample: int = 0
            encoding: str = ""
        torchaudio.AudioMetaData = _AudioMetaData
except Exception:
    pass

# Allow omegaconf types in torch.load — pyannote checkpoints require them
try:
    import torch.serialization
    from omegaconf.listconfig import ListConfig
    from omegaconf.dictconfig import DictConfig
    from omegaconf.base import ContainerMetadata
    torch.serialization.add_safe_globals([ListConfig, DictConfig, ContainerMetadata])
except Exception:
    pass

# lightning_fabric defaults weights_only=True (PyTorch 2.6+), breaking pyannote checkpoints.
# Patch it to use weights_only=False — safe here because these are published model files.
try:
    import lightning_fabric.utilities.cloud_io as _lf_io
    import torch as _torch
    _original_load = _lf_io._load

    def _patched_load(path, map_location=None, weights_only=None):
        return _torch.load(path, map_location=map_location, weights_only=False)

    _lf_io._load = _patched_load
except Exception:
    pass

import whisperx

from advanced_diarization_service import advanced_diarize_transcript


def _device() -> str:
    if torch.cuda.is_available():
        return "cuda"
    # ctranslate2 (faster-whisper) does not support mps
    return "cpu"


def transcribe_file(
    audio_path: Path,
    model_name: str = "base",
    language: str | None = None,
    batch_size: int = 16,
    compute_type: str = "float32",
) -> list[dict]:
    """Transcribe audio with whisperx and return segment dicts compatible with advanced_diarize_transcript."""
    device = _device()
    # float32 is safest on CPU/MPS; use int8 on CUDA for speed
    if device == "cuda" and compute_type == "float32":
        compute_type = "float16"

    model = whisperx.load_model(model_name, device, compute_type=compute_type, language=language)
    audio = whisperx.load_audio(str(audio_path))
    result = model.transcribe(audio, batch_size=batch_size)

    detected_language = result.get("language", language or "en")
    model_a, metadata = whisperx.load_align_model(language_code=detected_language, device=device)
    aligned = whisperx.align(result["segments"], model_a, metadata, audio, device, return_char_alignments=False)

    segments = []
    for seg in aligned.get("segments", result.get("segments", [])):
        start = float(seg.get("start", 0.0))
        end = float(seg.get("end", start))
        segments.append(
            {
                "text": seg.get("text", ""),
                "start": start,
                "duration": max(0.0, end - start),
            }
        )
    return segments, detected_language


def main() -> None:
    parser = argparse.ArgumentParser(description="Transcribe and diarise a local audio file")
    parser.add_argument("audio", help="Path to the audio file (mp3, wav, m4a, …)")
    parser.add_argument("--model", default="base", help="Whisper model size (tiny/base/small/medium/large-v2)")
    parser.add_argument("--language", default=None, help="Force language code, e.g. en (auto-detected if omitted)")
    parser.add_argument("--output", default=None, help="Output JSON file path (default: <audio_stem>.diarized.json)")
    parser.add_argument("--no-pyannote", action="store_true", help="Skip pyannote and use energy-based fallback")
    args = parser.parse_args()

    audio_path = Path(args.audio).resolve()
    if not audio_path.exists():
        parser.exit(1, f"Error: file not found: {audio_path}\n")

    output_path = Path(args.output) if args.output else audio_path.with_suffix(".diarized.json")

    print(f"Transcribing {audio_path.name} …")
    segments, language = transcribe_file(audio_path, model_name=args.model, language=args.language)
    print(f"Detected language: {language}  |  {len(segments)} segment(s)")

    print("Diarising …")
    diarized = advanced_diarize_transcript(audio_path, segments, use_pyannote=not args.no_pyannote)

    payload = {
        "audio_file": str(audio_path),
        "language": language,
        "segments": diarized,
    }
    output_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved to {output_path}")

    # also print a readable summary
    for seg in diarized:
        start = seg.get("start", 0.0)
        m, s = divmod(int(start), 60)
        print(f"  [{m:02d}:{s:02d}] {seg.get('speaker', '?')}: {seg.get('text', '').strip()}")


if __name__ == "__main__":
    main()
