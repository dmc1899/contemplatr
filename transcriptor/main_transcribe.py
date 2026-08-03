from dotenv import load_dotenv
import transcribe_module

load_dotenv()

print("Environment variables loaded successfully.")


import os
from pathlib import Path
from typing import Optional
import torch
import whisperx
from whisperx.utils import get_writer
from whisperx.diarize import DiarizationPipeline


def transcribe_audio(audio_file, output_file=None):
    device = "cuda" if torch.cuda.is_available() else "cpu"
    batch_size = 16
    compute_type = "float16" if device == "cuda" else "int8"
    hf_token = os.getenv("HF_TOKEN", None)

    # 1. Transcribe with WhisperX
    model = whisperx.load_model("large-v3", device, compute_type=compute_type)
    audio = whisperx.load_audio(audio_file)
    result = model.transcribe(audio, batch_size=batch_size)

    # 2. Align Whisper output
    model_a, metadata = whisperx.load_align_model(
        language_code=result["language"], device=device
    )
    result = whisperx.align(
        result["segments"],
        model_a,
        metadata,
        audio,
        device,
        return_char_alignments=False,
    )

    # 3. Perform Speaker Diarization
    # Import directly from whisperx.diarize
    diarize_model = DiarizationPipeline(token=hf_token, device=device)
    diarize_segments = diarize_model(audio)

    # 4. Assign speaker labels
    result = whisperx.assign_word_speakers(diarize_segments, result)

    # Format transcript lines
    formatted_lines = []
    for segment in result["segments"]:
        speaker = segment.get("speaker", "UNKNOWN")
        start = segment["start"]
        end = segment["end"]
        text = segment["text"].strip()
        formatted_lines.append(f"[{start:05.1f}s - {end:05.1f}s] {speaker}: {text}")

    print("\n".join(formatted_lines))

    # Save to file if output_file is supplied
    if output_file:
        with open(output_file, "w", encoding="utf-8") as f:
            f.write("\n".join(formatted_lines) + "\n")
        print(f"\nSaved transcript to {output_file}")

    return result


if __name__ == "__main__":
    # Example Usage:
    # Set environment variable before running or via bash: export HF_TOKEN="your_token"
    # os.environ["HF_TOKEN"] = "hf_..."

    audio = "/Users/darraghmcconville/Documents/code/contemplatr/transcriptor/resources/hsca/audio/hsca-tom-robinson-interview.mp3"
    
    # Save as custom formatted text file:
    transcribe_audio(audio, output_file="tom-robinson-transcript.json")

    # Or save as subtitle file (.srt):
    # transcribe_audio(audio, output_file="output_folder/transcript.srt", output_format="srt")
