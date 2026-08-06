import sys
import whisperx
import torch

def transcribe_audio(audio_file):
    device = "cuda" if torch.cuda.is_available() else "cpu"
    batch_size = 16 # Reduce if low on VRAM
    compute_type = "float16" if device == "cuda" else "int8"
    hf_token = sys.env.get("HF_TOKEN", None)  # Set

    # 1. Transcribe with WhisperX
    # audio_file = "/Users/darraghmcconville/Documents/code/contemplatr/transcriptor/resources/hsca/audio/hsca-tom-robinson-interview.mp3"
    model = whisperx.load_model("large-v3", device, compute_type=compute_type)
    audio = whisperx.load_audio(audio_file)
    result = model.transcribe(audio, batch_size=batch_size)

    # 2. Align whisper output for sub-second timestamp precision
    model_a, metadata = whisperx.load_align_model(language_code=result["language"], device=device)
    result = whisperx.align(result["segments"], model_a, metadata, audio, device, return_char_alignments=False)

    # 3. Perform Speaker Diarization
    diarize_model = whisperx.DiarizationPipeline(use_auth_token=hf_token, device=device)
    diarize_segments = diarize_model(audio)

    # 4. Assign speaker labels to transcript segments
    result = whisperx.assign_word_speakers(diarize_segments, result)

    # Display diarized transcript
    for segment in result["segments"]:
        speaker = segment.get("speaker", "UNKNOWN")
        start = segment["start"]
        end = segment["end"]
        text = segment["text"].strip()
        print(f"[{start:05.1f}s - {end:05.1f}s] {speaker}: {text}")