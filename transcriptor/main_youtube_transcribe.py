import argparse
from pathlib import Path

from storage_layout import resolve_run_dir
from transcript_service import extract_video_id, save_transcript


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Retrieve and save a YouTube transcript")
    parser.add_argument("url", help="YouTube video URL")
    parser.add_argument(
        "output", 
        nargs="?", 
        default="transcript.txt", 
        help="Path or filename to save the transcript (defaults to transcript.txt)"
    )
    parser.add_argument(
        "--diarize", 
        action="store_true", 
        help="Emit diarized transcript segments"
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    try:
        video_id = extract_video_id(args.url)
        run_dir = resolve_run_dir(Path("."), video_id)

        transcript_path = save_transcript(
            args.url, 
            args.output, 
            diarize=args.diarize, 
            run_dir=run_dir
        )
        print(f"Transcript saved to {transcript_path}")
    except Exception as exc:  # pragma: no cover - exercised at runtime
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    main()