import argparse
import json
from pathlib import Path

from audio_service import download_audio, extract_video_id
from advanced_diarization_service import advanced_diarize_transcript
from manifest_service import write_manifest
from storage_layout import resolve_run_dir
from transcript_service import fetch_transcript_segments, save_transcript, save_transcript_from_segments


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Retrieve and save a YouTube transcript")
    parser.add_argument("url", help="YouTube video URL")
    parser.add_argument("output", nargs="?", default="transcript.txt", help="Path to save the transcript")
    parser.add_argument("--diarize", action="store_true", help="Emit diarized transcript segments in JSON")
    parser.add_argument("--diarize-advanced", action="store_true", help="Emit advanced audio-aware diarized segments in JSON")
    parser.add_argument("--download-audio", action="store_true", help="Download the audio for the video into the downloads folder")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    try:
        transcript_path = None
        audio_path = None
        advanced_transcript_path = None
        video_id = extract_video_id(args.url)
        run_dir = resolve_run_dir(Path("."), video_id)

        if args.download_audio:
            audio_path = download_audio(args.url, "audio.mp3", run_dir=run_dir)
            print(f"Audio saved to {audio_path}")

        if args.diarize or args.diarize_advanced:
            video_id, transcript_segments, language, language_code, is_generated = fetch_transcript_segments(args.url)
            transcript_path = save_transcript_from_segments(
                video_id,
                transcript_segments,
                args.output,
                language,
                language_code,
                is_generated,
                diarize=args.diarize,
                run_dir=run_dir,
            )
        else:
            transcript_path = save_transcript(args.url, args.output, diarize=False, run_dir=run_dir)

        print(f"Transcript saved to {transcript_path}")

        if args.diarize_advanced:
            if audio_path is None:
                parser.exit(1, "Error: --diarize-advanced requires --download-audio\n")

            advanced_transcript_path = transcript_path.parent / f"{transcript_path.stem}.advanced.json"
            advanced_payload = {
                "video_id": extract_video_id(args.url),
                "language": language,
                "language_code": language_code,
                "is_generated": is_generated,
                "transcript": transcript_segments,
                "advanced_diarized_segments": advanced_diarize_transcript(audio_path, transcript_segments),
            }
            advanced_transcript_path.write_text(json.dumps(advanced_payload, indent=2, ensure_ascii=False), encoding="utf-8")
            print(f"Advanced diarized transcript saved to {advanced_transcript_path}")

        if audio_path is not None or advanced_transcript_path is not None:
            manifest_path = write_manifest(
                video_id,
                transcript_path,
                audio_path,
                advanced_transcript_path=advanced_transcript_path,
                run_dir=run_dir,
            )
            print(f"Manifest saved to {manifest_path}")
    except Exception as exc:  # pragma: no cover - exercised at runtime
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
