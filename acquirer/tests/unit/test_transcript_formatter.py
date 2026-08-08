"""
Unit tests for transcript formatter module.

Tests multi-format transcript storage and conversion:
- JSON format (primary with metadata)
- Plain text format (human-readable)
- SRT format (subtitle generation)
"""

import json
import pytest
import tempfile
import os
import sys
from pathlib import Path
from datetime import datetime

# Add acquirer to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'src'))

from acquirer.transcript_formatter import (
    TranscriptFormatter,
    TranscriptMetadata,
    save_transcript_formats,
    generate_srt,
)


class TestTranscriptMetadata:
    """Test TranscriptMetadata dataclass."""
    
    def test_create_metadata(self):
        """Test creating metadata object."""
        metadata = TranscriptMetadata(
            video_id="abc123",
            language="en",
            is_generated=False,
            snippet_count=10
        )
        
        assert metadata.video_id == "abc123"
        assert metadata.language == "en"
        assert metadata.is_generated is False
        assert metadata.snippet_count == 10
    
    def test_metadata_with_timestamps(self):
        """Test metadata with extraction timestamp."""
        now = datetime.utcnow().isoformat() + "Z"
        metadata = TranscriptMetadata(
            video_id="xyz789",
            language="en",
            is_generated=True,
            extracted_at=now
        )
        
        assert metadata.extracted_at == now


class TestTranscriptFormatterToJson:
    """Test JSON format generation."""
    
    def test_to_json_basic(self):
        """Test converting transcript data to JSON format."""
        transcript_data = [
            {"text": "hello", "start": 0.0, "duration": 1.5},
            {"text": "world", "start": 1.5, "duration": 1.0},
        ]
        
        metadata = TranscriptMetadata(
            video_id="test123",
            language="en",
            is_generated=False,
            snippet_count=2
        )
        
        result = TranscriptFormatter.to_json(transcript_data, metadata)
        
        assert result["format_version"] == "1.0"
        assert result["metadata"]["video_id"] == "test123"
        assert result["metadata"]["language"] == "en"
        assert result["metadata"]["is_generated"] is False
        assert result["metadata"]["snippet_count"] == 2
        assert len(result["snippets"]) == 2
        assert result["snippets"][0]["text"] == "hello"
        assert result["snippets"][1]["text"] == "world"
    
    def test_to_json_preserves_timing(self):
        """Test that JSON preserves timing information."""
        transcript_data = [
            {"text": "first", "start": 0.08, "duration": 2.88},
            {"text": "second", "start": 1.839, "duration": 2.96},
        ]
        
        metadata = TranscriptMetadata(
            video_id="vid1",
            language="en",
            is_generated=False
        )
        
        result = TranscriptFormatter.to_json(transcript_data, metadata)
        
        assert result["snippets"][0]["start"] == 0.08
        assert result["snippets"][0]["duration"] == 2.88
        assert result["snippets"][1]["start"] == 1.839
        assert result["snippets"][1]["duration"] == 2.96


class TestTranscriptFormatterToPlainText:
    """Test plain text format generation."""
    
    def test_to_plain_text_basic(self):
        """Test converting transcript to plain text."""
        transcript_data = [
            {"text": "hello world", "start": 0.0, "duration": 1.5},
            {"text": "this is a test", "start": 1.5, "duration": 2.0},
        ]
        
        result = TranscriptFormatter.to_plain_text(transcript_data)
        
        assert "hello world" in result
        assert "this is a test" in result
        assert result == "hello world\nthis is a test"
    
    def test_to_plain_text_strips_whitespace(self):
        """Test that plain text strips extra whitespace."""
        transcript_data = [
            {"text": "  hello  ", "start": 0.0, "duration": 1.0},
            {"text": "\nworld\n", "start": 1.0, "duration": 1.0},
        ]
        
        result = TranscriptFormatter.to_plain_text(transcript_data)
        
        assert result == "hello\nworld"
    
    def test_to_plain_text_skips_empty(self):
        """Test that empty snippets are skipped."""
        transcript_data = [
            {"text": "hello", "start": 0.0, "duration": 1.0},
            {"text": "", "start": 1.0, "duration": 1.0},
            {"text": "world", "start": 2.0, "duration": 1.0},
        ]
        
        result = TranscriptFormatter.to_plain_text(transcript_data)
        
        assert result == "hello\nworld"
    
    def test_to_plain_text_cleans_excessive_newlines(self):
        """Test that excessive newlines are cleaned."""
        transcript_data = [
            {"text": "line1", "start": 0.0, "duration": 1.0},
            {"text": "line2", "start": 1.0, "duration": 1.0},
            {"text": "line3", "start": 2.0, "duration": 1.0},
        ]
        
        result = TranscriptFormatter.to_plain_text(transcript_data)
        
        # Should not have 3+ consecutive newlines
        assert "\n\n\n" not in result


class TestTranscriptFormatterToSrt:
    """Test SRT subtitle format generation."""
    
    def test_to_srt_basic(self):
        """Test converting transcript to SRT format."""
        transcript_data = [
            {"text": "hello world", "start": 0.0, "duration": 1.5},
            {"text": "this is a test", "start": 1.5, "duration": 2.0},
        ]
        
        result = TranscriptFormatter.to_srt(transcript_data)
        
        lines = result.split("\n")
        assert "1" in lines  # First cue number
        assert "2" in lines  # Second cue number
        assert "hello world" in result
        assert "this is a test" in result
        assert "-->" in result  # SRT time separator
    
    def test_to_srt_timing_format(self):
        """Test SRT time format (HH:MM:SS,mmm)."""
        transcript_data = [
            {"text": "test", "start": 0.08, "duration": 2.88},  # 0s to 2.96s
        ]
        
        result = TranscriptFormatter.to_srt(transcript_data)
        
        # Should contain proper SRT timing
        assert "00:00:00,080 --> 00:00:02,960" in result
    
    def test_to_srt_multi_minute(self):
        """Test SRT timing for longer durations."""
        transcript_data = [
            {"text": "one minute in", "start": 60.5, "duration": 1.0},  # 1:00.5 to 1:01.5
        ]
        
        result = TranscriptFormatter.to_srt(transcript_data)
        
        assert "00:01:00,500 --> 00:01:01,500" in result
    
    def test_to_srt_skips_empty(self):
        """Test that empty snippets are skipped in SRT."""
        transcript_data = [
            {"text": "first", "start": 0.0, "duration": 1.0},
            {"text": "", "start": 1.0, "duration": 1.0},
            {"text": "third", "start": 2.0, "duration": 1.0},
        ]
        
        result = TranscriptFormatter.to_srt(transcript_data)
        
        # Should only have 2 cues (first and third, not the empty one)
        # Numbering will be 1 and 3 since we skip empty entries
        assert "1\n" in result  # First cue
        assert "first" in result
        assert "3\n" in result  # Third cue (numbering is 1-indexed, not reset)
        assert "third" in result
    
    def test_seconds_to_srt_time(self):
        """Test individual SRT time conversion."""
        assert TranscriptFormatter._seconds_to_srt_time(0.0) == "00:00:00,000"
        assert TranscriptFormatter._seconds_to_srt_time(0.08) == "00:00:00,080"
        assert TranscriptFormatter._seconds_to_srt_time(2.96) == "00:00:02,960"
        assert TranscriptFormatter._seconds_to_srt_time(60.5) == "00:01:00,500"
        assert TranscriptFormatter._seconds_to_srt_time(3661.5) == "01:01:01,500"


class TestSaveTranscriptFormats:
    """Test multi-format saving."""
    
    def test_save_transcript_formats_creates_json_and_txt(self):
        """Test that both JSON and TXT files are created."""
        transcript_data = [
            {"text": "hello world", "start": 0.0, "duration": 1.5},
        ]
        
        metadata = TranscriptMetadata(
            video_id="test123",
            language="en",
            is_generated=False,
            snippet_count=1
        )
        
        with tempfile.TemporaryDirectory() as tmpdir:
            result = save_transcript_formats(
                transcript_data=transcript_data,
                metadata=metadata,
                output_dir=tmpdir
            )
            
            # Check both formats were saved
            assert "json" in result
            assert "text" in result
            
            # Verify files exist
            assert os.path.exists(result["json"])
            assert os.path.exists(result["text"])
            
            # Verify JSON structure
            with open(result["json"], 'r') as f:
                json_data = json.load(f)
            
            assert json_data["metadata"]["video_id"] == "test123"
            assert len(json_data["snippets"]) == 1
            
            # Verify TXT content
            with open(result["text"], 'r') as f:
                text_content = f.read()
            
            assert "hello world" in text_content
    
    def test_save_transcript_formats_custom_filename(self):
        """Test saving with custom filename base."""
        transcript_data = [
            {"text": "test", "start": 0.0, "duration": 1.0},
        ]
        
        metadata = TranscriptMetadata(
            video_id="vid1",
            language="en",
            is_generated=False
        )
        
        with tempfile.TemporaryDirectory() as tmpdir:
            result = save_transcript_formats(
                transcript_data=transcript_data,
                metadata=metadata,
                output_dir=tmpdir,
                filename_base="my_transcript"
            )
            
            # Files should use custom filename
            assert "my_transcript.json" in result["json"]
            assert "my_transcript.txt" in result["text"]


class TestGenerateSrt:
    """Test on-demand SRT generation from saved JSON."""
    
    def test_generate_srt_from_json(self):
        """Test generating SRT from previously saved JSON file."""
        transcript_data = [
            {"text": "hello world", "start": 0.0, "duration": 1.5},
            {"text": "this is a test", "start": 1.5, "duration": 2.0},
        ]
        
        metadata = TranscriptMetadata(
            video_id="test123",
            language="en",
            is_generated=False,
            snippet_count=2
        )
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # First save JSON
            saved = save_transcript_formats(
                transcript_data=transcript_data,
                metadata=metadata,
                output_dir=tmpdir
            )
            
            json_path = saved["json"]
            
            # Generate SRT from the saved JSON
            srt_path = generate_srt(json_path)
            
            assert srt_path is not None
            assert os.path.exists(srt_path)
            assert srt_path.endswith(".srt")
            
            # Verify SRT content
            with open(srt_path, 'r') as f:
                srt_content = f.read()
            
            assert "hello world" in srt_content
            assert "this is a test" in srt_content
            assert "-->" in srt_content
    
    def test_generate_srt_custom_output_path(self):
        """Test generating SRT with custom output path."""
        transcript_data = [
            {"text": "test", "start": 0.0, "duration": 1.0},
        ]
        
        metadata = TranscriptMetadata(
            video_id="vid1",
            language="en",
            is_generated=False
        )
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Save JSON
            saved = save_transcript_formats(
                transcript_data=transcript_data,
                metadata=metadata,
                output_dir=tmpdir
            )
            
            json_path = saved["json"]
            
            # Generate SRT to custom path
            custom_srt_path = os.path.join(tmpdir, "custom.srt")
            result_path = generate_srt(json_path, output_path=custom_srt_path)
            
            assert result_path == custom_srt_path
            assert os.path.exists(custom_srt_path)


class TestRealWorldTranscriptScenarios:
    """Test with realistic transcript data."""
    
    def test_funeral_home_transcript(self):
        """Test with actual transcript data from user's file."""
        transcript_data = [
            {"text": "i had gotten to the funeral home with", "start": 0.08, "duration": 2.88},
            {"text": "his body", "start": 1.839, "duration": 2.96},
            {"text": "uh something in the neighborhood of 11 o'clock at night", "start": 4.799, "duration": 4.0},
        ]
        
        metadata = TranscriptMetadata(
            video_id="dQw4w9WgXcQ",
            language="en",
            is_generated=False,
            snippet_count=len(transcript_data),
            extracted_at="2026-08-07T12:34:56Z"
        )
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Test all formats
            saved = save_transcript_formats(
                transcript_data=transcript_data,
                metadata=metadata,
                output_dir=tmpdir
            )
            
            # Verify JSON
            with open(saved["json"], 'r') as f:
                json_data = json.load(f)
            
            assert json_data["metadata"]["is_generated"] is False
            assert json_data["metadata"]["language"] == "en"
            assert len(json_data["snippets"]) == 3
            
            # Verify plain text is readable
            with open(saved["text"], 'r') as f:
                text = f.read()
            
            assert "i had gotten to the funeral home with" in text
            assert "his body" in text
            
            # Verify SRT can be generated
            srt_path = generate_srt(saved["json"])
            with open(srt_path, 'r') as f:
                srt = f.read()
            
            assert "00:00:00,080 --> 00:00:02,960" in srt
            assert "00:00:01,839 --> 00:00:04,799" in srt
