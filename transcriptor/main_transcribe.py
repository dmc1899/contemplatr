import os
import sys
import logging
import time
from pathlib import Path
from typing import Optional

import torch
import whisperx
from whisperx.diarize import DiarizationPipeline
from whisperx.utils import get_writer

from dotenv import load_dotenv

load_dotenv()  # Load environment variables from .env file

# Setup structured logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("Transcriptor")

# Define a callback that accepts the single float percentage (0.0 to 100.0 or 0 to 1) passed by WhisperX
def custom_diarization_hook(progress):
    # WhisperX passes progress as a float (e.g., 0.25 for 25% or up to 100)
    logger.info(f"Diarization progress: {progress * 100:.1f}%" if progress <= 1.0 else f"Diarization progress: {progress:.1f}%")

def transcribe_audio(
    audio_file: str, 
    output_dir: str = ".", 
    output_format: str = "json"
):
    """
    Transcribe and diarize audio using WhisperX, saving output via built-in writers.
    
    :param audio_file: Path to input audio file.
    :param output_dir: Directory where transcript files will be saved.
    :param output_format: 'json', 'srt', 'vtt', 'txt', or 'tsv'.
    """
    start_time = time.time()
    device = "cuda" if torch.cuda.is_available() else "cpu"
    batch_size = 16
    compute_type = "float16" if device == "cuda" else "int8"
    hf_token = os.getenv("HF_TOKEN", None)

    logger.info(f"Starting pipeline on device: '{device}'...")

    # 1. Load Audio
    logger.info(f"Loading audio file: {audio_file}")
    audio = whisperx.load_audio(audio_file)

    # Custom VAD options to prevent dropping soft speech or quick sentences
    vad_options = {
        "vad_onset": 0.6,   # Lower = more sensitive to starting speech (default 0.500)
        "vad_offset": 0.7,  # Lower = keeps trailing sentence ends (default 0.363)
    }

    # 2. Transcribe
    # logger.info("Loading Whisper 'large-v3' model...")
    # model = whisperx.load_model("large-v3", device, compute_type=compute_type)
    logger.info("Loading Whisper 'large-v3' model with high-recall VAD settings...")
    model = whisperx.load_model(
        "large-v3", 
        device=device, 
        compute_type=compute_type,
        vad_options=vad_options  # <--- Pass vad_options here!
    )


    logger.info("Running transcription with high-recall settings...")
    

    
    logger.info("Running transcription...")
    #result = model.transcribe(audio, batch_size=batch_size, print_progress=True, vad_options=vad_options)

    result = model.transcribe(
            audio, 
            batch_size=batch_size, 
            print_progress=True)

    # 3. Align Timestamps
    logger.info("Aligning phonemes...")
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
        print_progress=True
    )

    # 4. Speaker Diarization
    if not hf_token:
        logger.warning("HF_TOKEN not set! Skipping diarization.")
    else:
        logger.info("Running PyAnnote diarization...")
        diarize_model = DiarizationPipeline(token=hf_token, device=device)

        diarize_segments = diarize_model(audio,
                                         min_speakers=2, 
                                         max_speakers=3,
                                         progress_callback=custom_diarization_hook)
        result = whisperx.assign_word_speakers(diarize_segments, result)

    # 5. Export using built-in WhisperX Writer
    logger.info(f"Exporting output as {output_format.upper()}...")
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # get_writer automatically creates <audio_filename>.<format> inside output_dir
    writer = get_writer(output_format, str(out_dir))
    writer_args = {
        "max_line_width": None,
        "max_line_count": None,
        "highlight_words": False
    }
    writer(result, audio_file, writer_args)

    elapsed = time.time() - start_time
    logger.info(f"Done! Saved transcript in {elapsed:.2f}s to '{out_dir.resolve()}'")
    
    return result


if __name__ == "__main__":
    audio_path = "/Users/darraghmcconville/Documents/code/contemplatr/transcriptor/resources/hsca/audio/hsca-tom-robinson-interview.mp3"
    
    # Will save to ./transcripts/hsca-tom-robinson-interview.json
    transcribe_audio(audio_path, output_dir="./transcripts", output_format="json")