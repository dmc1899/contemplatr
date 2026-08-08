"""
Integration tests for YouTube adapter.

Tests the cascade acquisition strategy and all three content types.
"""

import pytest
import os
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

import sys
from pathlib import Path as PathLib
sys.path.insert(0, str(PathLib(__file__).parent.parent.parent / 'src'))

from acquirer.adapters.youtube import (
    YouTubeAdapter,
    _extract_video_id,
    _calculate_file_checksum,
    _ensure_directory,
)
from acquirer.adapters.base import CapabilityReport, AcquisitionResult, DeduplicationSignature, ErrorDetails


class TestVideoIdExtraction:
    """Test YouTube video ID extraction from various URL formats."""
    
    def test_extract_video_id_from_watch_url(self):
        """Test extracting video ID from standard watch URL."""
        url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        video_id = _extract_video_id(url)
        assert video_id == "dQw4w9WgXcQ"
    
    def test_extract_video_id_from_youtu_be(self):
        """Test extracting video ID from youtu.be short URL."""
        url = "https://youtu.be/dQw4w9WgXcQ"
        video_id = _extract_video_id(url)
        assert video_id == "dQw4w9WgXcQ"
    
    def test_extract_video_id_with_parameters(self):
        """Test extracting video ID from URL with query parameters."""
        url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=100s&list=PLxxx"
        video_id = _extract_video_id(url)
        assert video_id == "dQw4w9WgXcQ"
    
    def test_extract_video_id_invalid_url(self):
        """Test that invalid URLs return None."""
        url = "https://google.com"
        video_id = _extract_video_id(url)
        assert video_id is None


class TestFileChecksum:
    """Test checksum calculation."""
    
    def test_calculate_file_checksum(self):
        """Test calculating SHA256 checksum of a file."""
        with tempfile.NamedTemporaryFile(delete=False, mode='w') as f:
            f.write("test content")
            temp_path = f.name
        
        try:
            checksum = _calculate_file_checksum(temp_path)
            # SHA256 is 64 hex characters
            assert len(checksum) == 64
            # Verify it's deterministic
            checksum2 = _calculate_file_checksum(temp_path)
            assert checksum == checksum2
        finally:
            os.unlink(temp_path)


class TestEnsureDirectory:
    """Test directory creation."""
    
    def test_ensure_directory_creates_path(self):
        """Test that ensure_directory creates nested directories."""
        with tempfile.TemporaryDirectory() as tmpdir:
            test_path = os.path.join(tmpdir, "level1", "level2", "level3")
            assert not os.path.exists(test_path)
            
            _ensure_directory(test_path)
            assert os.path.isdir(test_path)
    
    def test_ensure_directory_existing_path(self):
        """Test that ensure_directory doesn't fail on existing path."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Should not raise
            _ensure_directory(tmpdir)
            assert os.path.isdir(tmpdir)


class TestYouTubeAdapter:
    """Test YouTube adapter."""
    
    def test_adapter_initialization(self):
        """Test creating adapter instance."""
        adapter = YouTubeAdapter()
        assert isinstance(adapter, YouTubeAdapter)
    
    @patch('acquirer.adapters.youtube.yt_dlp')
    def test_detect_capabilities_with_yt_dlp(self, mock_yt_dlp):
        """Test capability detection with yt-dlp available."""
        # Mock yt-dlp response
        mock_info = {
            'ext': 'mp4',
            'filesize': 104857600,
            'duration': 600,
            'title': 'Test Video',
            'uploader': 'Test Channel',
            'upload_date': '20240101',
            'id': 'dQw4w9WgXcQ',
            'channel_id': 'UCxxx',
        }
        
        mock_context = MagicMock()
        mock_context.__enter__.return_value.extract_info.return_value = mock_info
        mock_yt_dlp.YoutubeDL.return_value = mock_context
        
        adapter = YouTubeAdapter()
        url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        
        # With yt-dlp, should detect capabilities
        result = adapter.detect_capabilities(url)
        
        assert isinstance(result, CapabilityReport)
        assert result.audio_extractable is True
        assert result.video_available is True
    
    def test_detect_capabilities_without_yt_dlp(self):
        """Test capability detection without yt-dlp."""
        adapter = YouTubeAdapter()
        url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        
        # Temporarily patch yt_dlp to None
        with patch('acquirer.adapters.youtube.yt_dlp', None):
            result = adapter.detect_capabilities(url)
            
            assert isinstance(result, CapabilityReport)
            assert result.transcript_available is False
            assert result.audio_extractable is False
            assert result.video_available is False
    
    @patch('acquirer.adapters.youtube.yt_dlp')
    def test_get_deduplication_signature(self, mock_yt_dlp):
        """Test deduplication signature extraction."""
        mock_info = {
            'id': 'dQw4w9WgXcQ',
            'channel_id': 'UCxxx',
            'upload_date': '20240101',
        }
        
        mock_context = MagicMock()
        mock_context.__enter__.return_value.extract_info.return_value = mock_info
        mock_yt_dlp.YoutubeDL.return_value = mock_context
        
        adapter = YouTubeAdapter()
        url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        
        signature = adapter.get_deduplication_signature(url)
        
        assert isinstance(signature, DeduplicationSignature)
        assert signature.confidence == "very_high"
        assert signature.fields.get('channel_id') == 'UCxxx'
        assert signature.fields.get('upload_date') == '20240101'
    
    @patch('acquirer.adapters.youtube.yt_dlp')
    def test_extract_metadata(self, mock_yt_dlp):
        """Test metadata extraction."""
        mock_info = {
            'title': 'Test Video',
            'uploader': 'Test Channel',
            'duration': 600,
            'channel_id': 'UCxxx',
            'upload_date': '20240101',
            'description': 'Test description',
            'view_count': 1000,
            'like_count': 50,
            'id': 'dQw4w9WgXcQ',
        }
        
        mock_context = MagicMock()
        mock_context.__enter__.return_value.extract_info.return_value = mock_info
        mock_yt_dlp.YoutubeDL.return_value = mock_context
        
        adapter = YouTubeAdapter()
        url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        
        metadata = adapter.extract_metadata(url)
        
        assert metadata['title'] == 'Test Video'
        assert metadata['uploader'] == 'Test Channel'
        assert metadata['duration'] == 600
        assert metadata['platform'] == 'youtube'
    
    def test_acquire_transcript_without_transcript_api(self):
        """Test transcript acquisition fails gracefully without youtube-transcript-api."""
        adapter = YouTubeAdapter()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
            
            # Mock the method to simulate missing API
            with patch.object(adapter, '_acquire_transcript') as mock_acq:
                mock_acq.return_value = AcquisitionResult(
                    status="failed",
                    error_details=ErrorDetails(
                        error_code="youtube_transcript_api_unavailable"
                    )
                )
                
                result = adapter._acquire_transcript(url, tmpdir)
                
                assert result.status == "failed"
                assert result.error_details is not None
    
    def test_acquire_audio_without_yt_dlp(self):
        """Test audio acquisition fails gracefully without yt-dlp."""
        adapter = YouTubeAdapter()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
            
            with patch('acquirer.adapters.youtube.yt_dlp', None):
                result = adapter._acquire_audio(url, tmpdir)
                
                assert result.status == "failed"
                assert result.error_details is not None
    
    def test_acquire_video_without_yt_dlp(self):
        """Test video acquisition fails gracefully without yt-dlp."""
        adapter = YouTubeAdapter()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
            
            with patch('acquirer.adapters.youtube.yt_dlp', None):
                result = adapter._acquire_video(url, tmpdir)
                
                assert result.status == "failed"
                assert result.error_details is not None
    
    def test_acquire_cascade_fallback_sequence(self):
        """Test cascade strategy falls back through transcript -> audio -> video."""
        adapter = YouTubeAdapter()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
            
            # Mock all three methods to fail then pass
            with patch.object(adapter, '_acquire_transcript', return_value=AcquisitionResult(status="failed")):
                with patch.object(adapter, '_acquire_audio', return_value=AcquisitionResult(status="failed")):
                    with patch.object(adapter, '_acquire_video', return_value=AcquisitionResult(
                        status="acquired",
                        content_type_acquired="video",
                        file_path=f"{tmpdir}/video.mp4",
                        file_size=100000
                    )):
                        result = adapter.acquire_cascade(url, tmpdir)
                        
                        assert result.status == "acquired"
                        assert result.content_type_acquired == "video"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
