import argparse
from pathlib import Path

from audio_service import download_audio, extract_video_id
from storage_layout import resolve_run_dir


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Download audio for a YouTube video")
    parser.add_argument("url", help="YouTube video URL")
    parser.add_argument(
        "--download-audio",
        action="store_true",
        help="Download the audio for the video into the downloads folder",
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    try:
        if args.download_audio:
            video_id = extract_video_id(args.url)
            run_dir = resolve_run_dir(Path("."), video_id)

            audio_path = download_audio(args.url, "audio.mp3", run_dir=run_dir)
            print(f"Audio saved to {audio_path}")
    except Exception as exc:  # pragma: no cover - exercised at runtime
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    main()