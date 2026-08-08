"""
Transcript formatting utilities for multi-format storage.

Supports:
- JSON (primary): Structured format with metadata and timing information
- Plain Text (export): Human-readable continuous text
- SRT (on-demand): Subtitle format for video player integration
"""

import json
import logging
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, asdict
from datetime import timedelta

logger = logging.getLogger(__name__)


@dataclass
class TranscriptMetadata:
    """Metadata about extracted transcript."""
    video_id: str
    language: str
    is_generated: bool
    total_duration_seconds: Optional[float] = None
    snippet_count: Optional[int] = None
    extracted_at: Optional[str] = None


class TranscriptFormatter:
    """Format transcript data in multiple formats."""
    
    @staticmethod
    def to_json(
        transcript_data: List[Dict[str, Any]],
        metadata: TranscriptMetadata
    ) -> Dict[str, Any]:
        """
        Convert transcript to JSON format (primary storage).
        
        Preserves all timing and metadata information for archival and processing.
        
        Args:
            transcript_data: List of dicts with 'text', 'start', 'duration' keys
            metadata: TranscriptMetadata object with video info
        
        Returns:
            Dictionary suitable for JSON serialization
        """
        return {
            "metadata": asdict(metadata),
            "snippets": transcript_data,
            "format_version": "1.0"
        }
    
    @staticmethod
    def to_plain_text(transcript_data: List[Dict[str, Any]]) -> str:
        """
        Convert transcript to plain text (human-readable export).
        
        Joins all text snippets with newlines for easy reading.
        Useful for manual review, searching, and distribution.
        
        Args:
            transcript_data: List of dicts with 'text', 'start', 'duration' keys
        
        Returns:
            Plain text string with snippets joined by newlines
        """
        lines = []
        
        if isinstance(transcript_data, list):
            for entry in transcript_data:
                text = entry.get('text', '').strip()
                if text:
                    lines.append(text)
        
        # Join with newlines, handling paragraph breaks
        text = "\n".join(lines)
        
        # Clean up excessive whitespace while preserving paragraph structure
        # Replace 3+ newlines with 2 newlines
        while "\n\n\n" in text:
            text = text.replace("\n\n\n", "\n\n")
        
        return text.strip()
    
    @staticmethod
    def to_srt(transcript_data: List[Dict[str, Any]]) -> str:
        """
        Convert transcript to SRT subtitle format.
        
        Generates standard SubRip format for use with video players.
        Each snippet becomes a subtitle entry with timing information.
        
        Args:
            transcript_data: List of dicts with 'text', 'start', 'duration' keys
        
        Returns:
            SRT format string (cue entries with index, timing, and text)
        
        Example output:
            1
            00:00:00,080 --> 00:00:02,960
            i had gotten to the funeral home with
            
            2
            00:00:01,839 --> 00:00:04,799
            his body
        """
        srt_entries = []
        
        for idx, entry in enumerate(transcript_data, 1):
            start = entry.get('start', 0)
            duration = entry.get('duration', 0)
            text = entry.get('text', '').strip()
            
            if not text:
                continue
            
            end = start + duration
            
            # Convert seconds to SRT time format (HH:MM:SS,mmm)
            start_time = TranscriptFormatter._seconds_to_srt_time(start)
            end_time = TranscriptFormatter._seconds_to_srt_time(end)
            
            srt_entries.append(
                f"{idx}\n{start_time} --> {end_time}\n{text}\n"
            )
        
        return "\n".join(srt_entries).strip()
    
    @staticmethod
    def _seconds_to_srt_time(seconds: float) -> str:
        """
        Convert seconds to SRT time format.
        
        Args:
            seconds: Time in seconds (can be float)
        
        Returns:
            String in format HH:MM:SS,mmm
        
        Example:
            0.08 -> "00:00:00,080"
            2.96 -> "00:00:02,960"
            65.5 -> "00:01:05,500"
        """
        td = timedelta(seconds=seconds)
        hours, remainder = divmod(int(td.total_seconds()), 3600)
        minutes, secs = divmod(remainder, 60)
        millis = int((td.total_seconds() % 1) * 1000)
        
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def save_transcript_formats(
    transcript_data: List[Dict[str, Any]],
    metadata: TranscriptMetadata,
    output_dir: str,
    filename_base: str = "transcript"
) -> Dict[str, str]:
    """
    Save transcript in multiple formats.
    
    Creates:
    - {filename_base}.json (primary: structured with metadata)
    - {filename_base}.txt (export: human-readable plain text)
    
    Args:
        transcript_data: List of dicts with 'text', 'start', 'duration' keys
        metadata: TranscriptMetadata object
        output_dir: Directory to save files
        filename_base: Base filename (without extension)
    
    Returns:
        Dict mapping format names to file paths
        Example: {
            "json": "/path/to/transcript.json",
            "text": "/path/to/transcript.txt"
        }
    """
    import os
    
    saved_files = {}
    
    try:
        # Save JSON (primary format)
        json_path = os.path.join(output_dir, f"{filename_base}.json")
        json_data = TranscriptFormatter.to_json(transcript_data, metadata)
        
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(json_data, f, indent=2, ensure_ascii=False)
        
        saved_files["json"] = json_path
        logger.debug(f"Saved transcript JSON: {json_path}")
    
    except Exception as e:
        logger.error(f"Failed to save JSON transcript: {e}")
    
    try:
        # Save plain text (export format)
        text_path = os.path.join(output_dir, f"{filename_base}.txt")
        plain_text = TranscriptFormatter.to_plain_text(transcript_data)
        
        with open(text_path, 'w', encoding='utf-8') as f:
            f.write(plain_text)
        
        saved_files["text"] = text_path
        logger.debug(f"Saved transcript text: {text_path}")
    
    except Exception as e:
        logger.error(f"Failed to save text transcript: {e}")
    
    return saved_files


def generate_srt(
    json_path: str,
    output_path: Optional[str] = None
) -> Optional[str]:
    """
    Generate SRT subtitle file from saved JSON transcript.
    
    Useful for on-demand generation without re-processing original data.
    
    Args:
        json_path: Path to previously saved transcript.json
        output_path: Path to save SRT file. If None, uses same dir as JSON.
    
    Returns:
        Path to generated SRT file, or None if generation failed
    """
    import os
    
    try:
        # Load transcript JSON
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        transcript_data = data.get("snippets", [])
        
        # Generate SRT
        srt_content = TranscriptFormatter.to_srt(transcript_data)
        
        # Determine output path
        if output_path is None:
            base_dir = os.path.dirname(json_path)
            base_name = os.path.splitext(os.path.basename(json_path))[0]
            output_path = os.path.join(base_dir, f"{base_name}.srt")
        
        # Save SRT
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(srt_content)
        
        logger.info(f"Generated SRT subtitle file: {output_path}")
        return output_path
    
    except Exception as e:
        logger.error(f"Failed to generate SRT from {json_path}: {e}")
        return None
