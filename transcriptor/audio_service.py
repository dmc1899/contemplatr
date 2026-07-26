from __future__ import annotations

import subprocess
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from storage_layout import resolve_run_dir

try:
    import yt_dlp
except ImportError:  # pragma: no cover - exercised when dependency is unavailable
    yt_dlp = None

# yt_dlp is the native Python library for downloading YouTube audio and is
# preferred over shelling out to the bundled CLI binary. The subprocess fallback
# is only used when the Python package is unavailable.


def extract_video_id(youtube_url: str) -> str:
    parsed = urlparse(youtube_url)

    if parsed.netloc in {"youtube.com", "www.youtube.com", "m.youtube.com"}:
        video_id = parse_qs(parsed.query).get("v", [None])[0]
        if video_id:
            return video_id

    if parsed.netloc in {"youtu.be", "www.youtu.be"}:
        video_id = parsed.path.lstrip("/")
        if video_id:
            return video_id

    raise ValueError(f"Could not extract a YouTube video id from: {youtube_url}")


def download_audio(youtube_url: str, output_path: str, run_dir: str | Path | None = None) -> Path:
    """Download audio for a YouTube video and store it under an immutable run directory."""
    video_id = extract_video_id(youtube_url)

    requested_output = Path(output_path or "audio.mp3")
    output_name = requested_output.name or "audio.mp3"
    base_directory = requested_output.parent if requested_output.parent != Path("") else Path(".")
    if run_dir is not None:
        output_dir = Path(run_dir) / "audio"
    else:
        timestamp = datetime.now().strftime("%Y-%m-%dT%H-%M-%S")
        output_dir = base_directory / "downloads" / video_id / "audio" / timestamp
    output_dir.mkdir(parents=True, exist_ok=True)

    output = output_dir / output_name
    download_template = str(output.with_suffix(""))

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": download_template,
        "quiet": True,
        "noplaylist": True,
        "extractor_args": {
            "youtube": {
                "player_client": ["android"],
            }
        },
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }
        ],
    }

    if yt_dlp is not None:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.extract_info(youtube_url, download=True)
    else:
        binary = Path(__file__).resolve().parent.parent / "bin" / "yt-dlp_macos"
        if not binary.exists():
            raise RuntimeError(f"Could not find yt-dlp binary at {binary}")

        subprocess.run(
            [
                str(binary),
                "-f",
                "bestaudio/best",
                "--extract-audio",
                "--audio-format",
                "mp3",
                "--output",
                download_template,
                "--no-playlist",
                "--extractor-args",
                "youtube:player_client=android",
                youtube_url,
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    return output
