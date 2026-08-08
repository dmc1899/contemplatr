"""
YouTube video acquisition adapter.

Implements cascade strategy:
1. Extract transcript/captions (if available) → <30 seconds
2. Extract audio track → <2 minutes
3. Download full video → <3 minutes (fallback)
"""

import logging
import os
import re
import json
import hashlib
from pathlib import Path
from typing import Dict, Any, Optional, Tuple
from datetime import datetime

try:
    import yt_dlp
except ImportError:
    yt_dlp = None

try:
    from youtube_transcript_api import YouTubeTranscriptApi
    from youtube_transcript_api.formatters import TextFormatter
except ImportError:
    YouTubeTranscriptApi = None
    TextFormatter = None

try:
    import ffmpeg
except ImportError:
    ffmpeg = None

from .base import (
    AdapterInterface,
    CapabilityReport,
    AcquisitionResult,
    ErrorDetails,
    DeduplicationSignature,
    RetryStrategy,
)
from ..transcript_formatter import (
    TranscriptFormatter,
    TranscriptMetadata,
    save_transcript_formats,
)

logger = logging.getLogger(__name__)


# ============================================================================
# Utility Functions
# ============================================================================

def _extract_video_id(location: str) -> Optional[str]:
    """
    Extract YouTube video ID from various URL formats.
    
    Supports:
    - https://www.youtube.com/watch?v=<id>
    - https://youtu.be/<id>
    - https://youtube.com/watch?v=<id>&...
    """
    patterns = [
        r'(?:youtube\.com\/watch\?v=|youtu\.be\/)([a-zA-Z0-9_-]{11})',
        r'youtube\.com/watch\?.*v=([a-zA-Z0-9_-]{11})',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, location)
        if match:
            return match.group(1)
    
    return None


def _calculate_file_checksum(file_path: str, algorithm: str = "sha256") -> str:
    """
    Calculate checksum of a file.
    
    Args:
        file_path: Path to file
        algorithm: Hash algorithm (sha256, md5, sha1)
    
    Returns:
        Hex digest of file hash
    """
    hasher = hashlib.new(algorithm)
    
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            hasher.update(chunk)
    
    return hasher.hexdigest()


def _ensure_directory(path: str) -> None:
    """Ensure directory exists, creating if necessary."""
    Path(path).mkdir(parents=True, exist_ok=True)
    logger.debug(f"Directory ensured: {path}")


def _normalize_for_folder_name(text: str) -> str:
    """
    Normalize text to lowercase folder-safe format with hyphens.
    
    Converts to lowercase, replaces spaces and underscores with hyphens,
    removes special characters, and collapses multiple hyphens.
    
    Args:
        text: Text to normalize
    
    Returns:
        Normalized string safe for use as folder name
    
    Example:
        "The Amazing Video!" -> "the-amazing-video"
        "My_Cool_Channel" -> "my-cool-channel"
    """
    if not text:
        return "unknown"
    
    # Convert to lowercase
    normalized: str = text.lower()
    
    # Replace spaces and underscores with hyphens
    normalized = normalized.replace(" ", "-").replace("_", "-")
    
    # Remove special characters, keep only alphanumeric and hyphens
    normalized = re.sub(r"[^a-z0-9-]", "", normalized)
    
    # Collapse multiple hyphens into single hyphen
    normalized = re.sub(r"-+", "-", normalized)
    
    # Strip leading/trailing hyphens
    normalized = normalized.strip("-")
    
    # Ensure we have something
    if not normalized:
        return "unknown"
    
    return normalized


def _create_video_storage_subfolder(base_path: str, video_title: str, uploader: str) -> str:
    """
    Create a normalized subfolder for video transcript storage.
    
    Combines video uploader and title into a single hyphenated folder name.
    Format: {base_path}/youtube-{uploader}-{video-title}/
    
    Args:
        base_path: Base storage path
        video_title: Video title from metadata
        uploader: Channel/uploader name from metadata
    
    Returns:
        Full path to the normalized subfolder
    
    Example:
        create_video_storage_subfolder("./downloads/", "How to Code", "TechTutor")
        -> "./downloads/youtube-techtutor-how-to-code/"
    """
    uploader_normalized: str = _normalize_for_folder_name(uploader)
    title_normalized: str = _normalize_for_folder_name(video_title)
    
    # Combine with prefix
    folder_name: str = f"youtube-{uploader_normalized}-{title_normalized}"
    full_path: str = os.path.join(base_path, folder_name)
    
    _ensure_directory(full_path)
    logger.info(f"Created video storage subfolder: {full_path}")
    
    return full_path


# ============================================================================
# YouTube Adapter
# ============================================================================

class YouTubeAdapter(AdapterInterface):
    """Adapter for YouTube video acquisition."""
    
    def detect_capabilities(self, location: str) -> CapabilityReport:
        """
        Detect what content is available for YouTube video.
        
        Probes using yt-dlp to determine:
        - Transcript/captions available?
        - Audio extractable?
        - Video available?
        - Estimated size
        """
        logger.info(f"Detecting capabilities for YouTube: {location}")
        
        if not yt_dlp:
            logger.error("yt-dlp not installed")
            return CapabilityReport(
                transcript_available=False,
                audio_extractable=False,
                video_available=False
            )
        
        try:
            video_id = _extract_video_id(location)
            if not video_id:
                logger.error(f"Could not extract video ID from {location}")
                return CapabilityReport(
                    transcript_available=False,
                    audio_extractable=False,
                    video_available=False
                )
            
            # Extract info using yt-dlp
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'skip_download': True,
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(location, download=False)
            
            # Check for transcripts
            transcript_available = False
            transcript_lang = None
            if YouTubeTranscriptApi:
                try:
                    api = YouTubeTranscriptApi()
                    transcript_list = api.list(video_id)
                    # Check if any transcripts are available
                    for transcript in transcript_list:
                        transcript_available = True
                        transcript_lang = transcript.language_code
                        break
                except Exception as e:
                    logger.debug(f"No transcripts available: {e}")
            
            # Estimate sizes
            size_estimate = info.get('filesize') or info.get('filesize_approx')
            
            return CapabilityReport(
                transcript_available=transcript_available,
                transcript_language=transcript_lang or "en",
                audio_extractable=True,  # YouTube always allows audio extraction
                video_available=True,
                format=info.get('ext', 'mp4'),
                size_estimate=size_estimate
            )
        
        except Exception as e:
            logger.error(f"Error detecting capabilities: {str(e)}")
            return CapabilityReport(
                transcript_available=False,
                audio_extractable=False,
                video_available=False
            )
    
    def acquire_cascade(
        self,
        location: str,
        storage_path: str,
        retry_strategy: Optional[RetryStrategy] = None
    ) -> AcquisitionResult:
        """
        Execute cascade acquisition for YouTube video.
        
        Strategy:
        1. Try transcript/captions (1st priority)
        2. Try audio extraction (2nd priority)
        3. Try video download (fallback)
        """
        video_id = _extract_video_id(location)
        logger.info(
            f"Starting cascade acquisition for YouTube: video_id={video_id}, "
            f"location={location}, storage={storage_path}"
        )
        
        # Step 1: Try transcript
        logger.debug("Step 1: Attempting transcript extraction")
        result = self._acquire_transcript(location, storage_path)
        if result.status == "acquired":
            logger.info(f"Step 1 succeeded: transcript acquired")
            return result
        
        # Step 2: Try audio
        logger.info("Step 1 failed, proceeding to step 2: audio extraction")
        result = self._acquire_audio(location, storage_path)
        if result.status == "acquired":
            logger.info(f"Step 2 succeeded: audio acquired")
            return result
        
        # Step 3: Try video (fallback)
        logger.info("Step 2 failed, proceeding to step 3: video download")
        result = self._acquire_video(location, storage_path)
        logger.info(f"Step 3 completed: status={result.status}")
        
        return result
    
    def get_deduplication_signature(self, location: str) -> DeduplicationSignature:
        """
        Generate deduplication signature for YouTube video.
        
        Uses: (upload_date, channel_id) as unique identifier with very_high confidence.
        Falls back to video_id if metadata unavailable.
        """
        logger.info(f"Extracting deduplication signature for YouTube: {location}")
        
        if not yt_dlp:
            logger.warning("yt-dlp not installed, using basic signature")
            return DeduplicationSignature(
                fields={"video_id": _extract_video_id(location) or "unknown"},
                confidence="medium"
            )
        
        try:
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'skip_download': True,
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(location, download=False)
            
            upload_date = info.get('upload_date')  # YYYYMMDD format
            channel_id = info.get('channel_id')
            video_id = info.get('id')
            
            # Primary signature: upload_date + channel_id (very_high confidence)
            if upload_date and channel_id:
                return DeduplicationSignature(
                    fields={
                        "source": "youtube",
                        "upload_date": upload_date,
                        "channel_id": channel_id,
                        "video_id": video_id,
                    },
                    confidence="very_high"
                )
            
            # Fallback: video_id alone (high confidence)
            return DeduplicationSignature(
                fields={
                    "source": "youtube",
                    "video_id": video_id or _extract_video_id(location),
                },
                confidence="high"
            )
        
        except Exception as e:
            logger.error(f"Error extracting dedup signature: {str(e)}")
            # Last resort: use extracted video ID
            return DeduplicationSignature(
                fields={
                    "video_id": _extract_video_id(location) or "unknown",
                },
                confidence="medium"
            )
    
    def extract_metadata(self, location: str) -> Dict[str, Any]:
        """
        Extract metadata for YouTube video.
        
        Returns comprehensive VideoMetadata-compatible dictionary with:
        - title, uploader, duration
        - transcript_available status
        - channel_id, upload_date
        """
        logger.info(f"Extracting metadata for YouTube: {location}")
        
        if not yt_dlp:
            logger.warning("yt-dlp not installed, returning minimal metadata")
            return {
                "title": "Unknown",
                "uploader": "Unknown",
                "duration": 0,
                "platform": "youtube"
            }
        
        try:
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'skip_download': True,
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(location, download=False)
            
            # Check for transcript availability
            transcript_available = False
            if YouTubeTranscriptApi:
                try:
                    video_id = info.get('id')
                    if video_id:
                        api = YouTubeTranscriptApi()
                        transcript_list = api.list(video_id)
                        # If we can iterate over transcripts, they're available
                        transcript_available = any(True for _ in transcript_list)
                except Exception:
                    pass
            
            return {
                "title": info.get('title', 'Unknown'),
                "uploader": info.get('uploader', 'Unknown'),
                "duration": info.get('duration', 0),
                "channel_id": info.get('channel_id'),
                "upload_date": info.get('upload_date'),
                "description": info.get('description', ''),
                "view_count": info.get('view_count'),
                "like_count": info.get('like_count'),
                "transcript_available": transcript_available,
                "platform": "youtube",
                "url": location,
            }
        
        except Exception as e:
            logger.error(
                f"Error extracting metadata: {str(e)}. "
                f"Returning minimal metadata as fallback"
            )
            return {
                "title": "Unknown",
                "uploader": "Unknown",
                "duration": 0,
                "platform": "youtube",
                "error": str(e)
            }
    
    # ========================================================================
    # Private Methods
    # ========================================================================
    
    def _acquire_transcript(self, location: str, storage_path: str) -> AcquisitionResult:
        """
        Extract transcript/captions from YouTube video.
        
        Priority:
        1. Manually created transcripts (highest quality)
        2. Auto-generated transcripts (fallback)
        3. Captions in target language
        
        Returns:
            AcquisitionResult with status and path if successful
        """
        try:
            logger.info(f"Attempting transcript extraction for {location}")
            
            if not YouTubeTranscriptApi:
                logger.warning("youtube-transcript-api not installed")
                return AcquisitionResult(status="failed")
            
            video_id: str = _extract_video_id(location)
            if not video_id:
                logger.error("Could not extract video ID")
                return AcquisitionResult(
                    status="failed",
                    error_details=ErrorDetails(
                        error_code="invalid_url",
                        error_message="Could not extract video ID from URL",
                        retry_possible=False
                    )
                )
            
            # Extract video metadata to get title and uploader for folder naming
            try:
                video_metadata: Dict[str, Any] = self.extract_metadata(location)
                video_title: str = video_metadata.get('title', 'unknown-video')
                uploader: str = video_metadata.get('uploader', 'unknown-channel')
            except Exception as e:
                logger.warning(f"Could not extract video metadata: {e}, using defaults")
                video_title = "unknown-video"
                uploader = "unknown-channel"
            
            # Create normalized subfolder for this video
            storage_path = _create_video_storage_subfolder(storage_path, video_title, uploader)
            
            # Ensure storage directory exists
            _ensure_directory(storage_path)
            
            # Try to get transcripts
            api = YouTubeTranscriptApi()
            transcript_list = api.list(video_id)
            
            # Priority: manually created > auto-generated
            transcript = None
            try:
                # Try to find manually created transcript first
                transcript = transcript_list.find_manually_created_transcript(['en'])
            except:
                try:
                    # Fall back to any available transcript
                    transcript = transcript_list.find_transcript(['en'])
                except:
                    # Last resort: get the first available
                    try:
                        transcript = next(iter(transcript_list))
                    except StopIteration:
                        transcript = None
            
            if not transcript:
                logger.info("No transcripts available")
                return AcquisitionResult(
                    status="failed",
                    error_details=ErrorDetails(
                        error_code="no_transcript",
                        error_message="No transcripts available for this video",
                        retry_possible=False
                    )
                )
            
            # Fetch transcript data
            transcript_data = transcript.fetch()
            
            # Convert FetchedTranscript to list of plain dicts
            if not isinstance(transcript_data, list):
                try:
                    # FetchedTranscript is iterable; convert to list of dicts
                    # Each item is a FetchedTranscriptSnippet - convert to dict via JSON serialization
                    transcript_list: list = []
                    for snippet in transcript_data:
                        # Convert object to dict by serializing and deserializing
                        if isinstance(snippet, dict):
                            transcript_list.append(snippet)
                        else:
                            # Try to serialize as JSON (works for dict-like objects)
                            try:
                                dict_snippet = json.loads(json.dumps(snippet, default=vars))
                            except (TypeError, ValueError):
                                # Fallback: try vars() directly
                                dict_snippet = vars(snippet) if hasattr(snippet, '__dict__') else {}
                            transcript_list.append(dict_snippet)
                    
                    transcript_data = [
                        {
                            'text': item.get('text', ''),
                            'start': item.get('start', 0),
                            'duration': item.get('duration', 0)
                        }
                        for item in transcript_list
                    ]
                    logger.info(f"Converted FetchedTranscript to list ({len(transcript_data)} entries)")
                except Exception as e:
                    logger.error(f"Failed to convert transcript data to list: {e}")
                    return AcquisitionResult(
                        status="failed",
                        error_details=ErrorDetails(
                            error_code="invalid_transcript_format",
                            error_message="Failed to convert transcript data to list format",
                            retry_possible=False
                        )
                    )
            
            # Extract metadata
            is_generated = getattr(transcript, 'is_generated', False) if hasattr(transcript, 'is_generated') else False
            lang = getattr(transcript, 'language', 'unknown') if hasattr(transcript, 'language') else 'unknown'
            
            # Create transcript metadata
            metadata = TranscriptMetadata(
                video_id=video_id,
                language=lang,
                is_generated=is_generated,
                total_duration_seconds=None,  # Could extract from video if available
                snippet_count=len(transcript_data),
                extracted_at=datetime.utcnow().isoformat() + "Z"
            )
            
            # Save in multiple formats (JSON primary + plain text export)
            saved_files = save_transcript_formats(
                transcript_data=transcript_data,
                metadata=metadata,
                output_dir=storage_path,
                filename_base="transcript"
            )
            
            # Primary format is JSON
            if "json" not in saved_files:
                logger.error("Failed to save JSON transcript")
                return AcquisitionResult(
                    status="failed",
                    error_details=ErrorDetails(
                        error_code="transcript_save_failed",
                        error_message="Failed to save transcript in JSON format",
                        retry_possible=True
                    )
                )
            
            transcript_path = saved_files["json"]
            file_size = os.path.getsize(transcript_path)
            checksum = _calculate_file_checksum(transcript_path)
            
            logger.info(
                f"Transcript extracted successfully: formats={list(saved_files.keys())}, "
                f"json_size={file_size} bytes, snippets={len(transcript_data)}, "
                f"language={lang}, is_generated={is_generated}"
            )
            
            return AcquisitionResult(
                status="acquired",
                content_type_acquired="transcript",
                file_path=transcript_path,  # Points to JSON (primary format)
                file_size=file_size,
                file_checksum=checksum,
                metadata={
                    "format": "json",
                    "formats_available": list(saved_files.keys()),
                    "language": lang,
                    "is_generated": is_generated,
                    "snippet_count": len(transcript_data),
                    "plain_text_path": saved_files.get("text"),  # Reference to TXT export
                    "srt_generation_available": True
                }
            )
        
        except Exception as e:
            logger.warning(f"Transcript extraction failed: {str(e)}")
            return AcquisitionResult(
                status="failed",
                error_details=ErrorDetails(
                    error_code="transcript_error",
                    error_message=f"Transcript extraction failed: {str(e)}",
                    retry_possible=True
                )
            )
    
    def _acquire_audio(self, location: str, storage_path: str) -> AcquisitionResult:
        """
        Extract audio track from YouTube video.
        
        Uses yt-dlp with bestaudio format, then converts to MP3 via ffmpeg.
        
        Returns:
            AcquisitionResult with status and path if successful
        """
        try:
            logger.info(f"Attempting audio extraction for {location}")
            
            if not yt_dlp:
                logger.error("yt-dlp not installed")
                return AcquisitionResult(
                    status="failed",
                    error_details={"error_code": "yt_dlp_unavailable"}
                )
            
            # Ensure storage directory exists
            _ensure_directory(storage_path)
            
            audio_path = os.path.join(storage_path, "audio.mp3")
            
            # Configure yt-dlp for audio extraction
            ydl_opts = {
                'format': 'bestaudio/best',
                'postprocessors': [
                    {
                        'key': 'FFmpegExtractAudio',
                        'preferredcodec': 'mp3',
                        'preferredquality': '192',
                    }
                ],
                'outtmpl': os.path.join(storage_path, 'audio'),
                'quiet': False,
                'no_warnings': False,
            }
            
            # Download and extract audio
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(location, download=True)
            
            # yt-dlp creates {storage_path}/audio.mp3
            if os.path.exists(audio_path):
                file_size = os.path.getsize(audio_path)
                checksum = _calculate_file_checksum(audio_path)
                
                logger.info(
                f"Audio extracted successfully: format=mp3, size={audio_size} bytes, "
                f"path={audio_path}, bitrate=192kbps"
            )
                
                return AcquisitionResult(
                    status="acquired",
                    content_type_acquired="audio",
                    file_path=audio_path,
                    file_size=file_size,
                    file_checksum=checksum,
                    metadata={
                        "format": "mp3",
                        "duration": info.get('duration'),
                        "bitrate": "192",
                    }
                )
            else:
                logger.error("Audio file not created after extraction")
                return AcquisitionResult(
                    status="failed",
                    error_details=ErrorDetails(
                        error_code="audio_conversion_failed",
                        error_message="Audio file not created after extraction",
                        retry_possible=True
                    )
                )
        
        except Exception as e:
            logger.warning(f"Audio extraction failed: {str(e)}")
            return AcquisitionResult(
                status="failed",
                error_details=ErrorDetails(
                    error_code="audio_extraction_error",
                    error_message=f"Audio extraction failed: {str(e)}",
                    retry_possible=True
                )
            )
    
    def _acquire_video(self, location: str, storage_path: str) -> AcquisitionResult:
        """
        Download full video as fallback.
        
        Downloads best available format (typically H.264 + AAC in MP4 container).
        This is the last resort after transcript and audio extraction fail.
        
        Returns:
            AcquisitionResult with status and path if successful
        """
        try:
            logger.info(f"Attempting video download for {location}")
            
            if not yt_dlp:
                logger.error("yt-dlp not installed")
                return AcquisitionResult(
                    status="failed",
                    error_details={"error_code": "yt_dlp_unavailable"}
                )
            
            # Ensure storage directory exists
            _ensure_directory(storage_path)
            
            video_path = os.path.join(storage_path, "video.mp4")
            
            # Configure yt-dlp for video download
            ydl_opts = {
                'format': 'best[ext=mp4]/best',
                'outtmpl': os.path.join(storage_path, 'video'),
                'quiet': False,
                'no_warnings': False,
            }
            
            # Download video
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(location, download=True)
            
            # Check if video was downloaded
            # yt-dlp may save with different extension, so we check for any video file
            video_file = None
            for ext in ['mp4', 'webm', 'mkv']:
                candidate = os.path.join(storage_path, f'video.{ext}')
                if os.path.exists(candidate):
                    video_file = candidate
                    video_path = candidate
                    break
            
            if not video_file and os.path.exists(video_path):
                video_file = video_path
            
            if video_file:
                file_size = os.path.getsize(video_file)
                checksum = _calculate_file_checksum(video_file)
                
                logger.info(
                f"Video downloaded successfully: format={video_ext}, "
                f"size={video_size} bytes, path={video_file}"
            )
                
                return AcquisitionResult(
                    status="acquired",
                    content_type_acquired="video",
                    file_path=video_file,
                    file_size=file_size,
                    file_checksum=checksum,
                    metadata={
                        "format": "mp4",
                        "duration": info.get('duration'),
                        "width": info.get('width'),
                        "height": info.get('height'),
                        "fps": info.get('fps'),
                    }
                )
            else:
                logger.error("Video file not created after download")
                return AcquisitionResult(
                    status="failed",
                    error_details=ErrorDetails(
                        error_code="video_download_failed",
                        error_message="Video file not created after download",
                        retry_possible=True
                    )
                )
        
        except Exception as e:
            logger.warning(f"Video download failed: {str(e)}")
            return AcquisitionResult(
                status="failed",
                error_details=ErrorDetails(
                    error_code="video_download_error",
                    error_message=f"Video download failed: {str(e)}",
                    retry_possible=True
                )
            )
