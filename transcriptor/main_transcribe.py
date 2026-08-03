import os
import sys
import logging
import time
import torch
import whisperx
from whisperx.diarize import DiarizationPipeline
from dotenv import load_dotenv

load_dotenv()  # Load environment variables from .env file

# Setup structured logging to print timestamps and step progress to stdout
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("Transcriptor")


def transcribe_audio(audio_file: str, output_file: str = None):
    start_time = time.time()
    
    device = "cuda" if torch.cuda.is_available() else "cpu"
    batch_size = 16
    compute_type = "float16" if device == "cuda" else "int8"
    hf_token = os.getenv("HF_TOKEN", None)

    logger.info(f"Starting transcription pipeline on device: '{device}'...")

    # 1. Load Audio File
    logger.info(f"Loading audio file: {audio_file}")
    audio = whisperx.load_audio(audio_file)
    duration_secs = len(audio) / 16000  # whisperx resamples audio to 16kHz
    logger.info(f"Audio loaded successfully (~{duration_secs / 60:.2f} minutes long).")

    # 2. Transcribe
    logger.info("Loading Whisper 'large-v3' model...")
    model = whisperx.load_model("large-v3", device, compute_type=compute_type)
    
    logger.info("Running Whisper transcription...")
    # Setting print_progress=True displays WhisperX's built-in progress bar
    result = model.transcribe(audio, batch_size=batch_size, print_progress=True)
    logger.info(f"Transcription complete. Detected language: '{result['language']}'")

    # 3. Alignment
    logger.info("Loading forced alignment model...")
    model_a, metadata = whisperx.load_align_model(
        language_code=result["language"], device=device
    )
    
    logger.info("Aligning phonemes for sub-second timestamps...")
    result = whisperx.align(
        result["segments"],
        model_a,
        metadata,
        audio,
        device,
        return_char_alignments=False,
        print_progress=True  # Show alignment progress bar
    )
    logger.info("Alignment complete.")

    # 4. Diarization
    if not hf_token:
        logger.warning("HF_TOKEN not set! Speaker diarization will be skipped.")
    else:
        logger.info("Initializing PyAnnote Diarization Pipeline...")
        diarize_model = DiarizationPipeline(token=hf_token, device=device)
        
        logger.info("Running speaker diarization (this may take a few minutes)...")
        diarize_segments = diarize_model(audio)
        
        logger.info("Assigning speaker labels to text segments...")
        result = whisperx.assign_word_speakers(diarize_segments, result)
        logger.info("Diarization complete.")

    # 5. Format & Output
    formatted_lines = []
    for segment in result["segments"]:
        speaker = segment.get("speaker", "UNKNOWN")
        start, end = segment["start"], segment["end"]
        text = segment["text"].strip()
        formatted_lines.append(f"[{start:05.1f}s - {end:05.1f}s] {speaker}: {text}")

    if output_file:
        logger.info(f"Writing transcript to file: {output_file}")
        with open(output_file, "w", encoding="utf-8") as f:
            f.write("\n".join(formatted_lines) + "\n")

    elapsed = time.time() - start_time
    logger.info(f"Pipeline finished successfully in {elapsed:.2f} seconds!")
    
    return result


if __name__ == "__main__":
    audio_path = "/Users/darraghmcconville/Documents/code/contemplatr/transcriptor/resources/hsca/audio/hsca-tom-robinson-interview.mp3"
    transcribe_audio(audio_path, output_file="tom-robinson-transcript.txt")