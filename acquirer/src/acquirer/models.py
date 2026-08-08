"""
Data models for source acquisition system.

Entities:
- Source: Core entity representing an acquired piece of evidence
- Acquisition: Represents a single acquisition attempt for a source
- SourceMetadata: Type-specific metadata discriminated union
- AcquisitionManifest: Exportable catalogue of sources
- AccessLog: Audit trail of source access
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Literal, Optional, Union
from datetime import datetime
from uuid import UUID, uuid4
import logging

logger = logging.getLogger(__name__)


# ============================================================================
# Source Entity
# ============================================================================

@dataclass
class Source:
    """Core entity representing an acquired piece of multimedia evidence."""
    
    source_id: UUID = field(default_factory=uuid4)
    case_id: Optional[str] = None  # NULL for draft mode
    source_type: Literal[
        "youtube_video",
        "image",
        "pdf",
        "ebook",
        "audio_file",
        "generic",
        "paginated_webpage"
    ] = "generic"
    
    original_location: str = ""  # URL or file path (provenance)
    local_storage_path: str = ""  # Filesystem path to downloaded content
    
    acquisition_timestamp: Optional[datetime] = None
    acquired_by: str = ""  # Investigator ID
    
    status: Literal[
        "draft",  # Created but not yet finalized
        "pending",  # Acquisition in progress
        "acquired",  # Successfully acquired
        "partial",  # Partial acquisition
        "failed",  # All acquisition attempts failed
    ] = "draft"
    
    content_type_acquired: Optional[Literal["transcript", "audio", "video"]] = None
    
    # Type-specific metadata (will be discriminated union in actual implementation)
    metadata: Optional[Dict[str, Any]] = None
    
    # Sequence/Pagination Support
    sequence_number: Optional[int] = None  # Position in paginated sequence (1-based)
    sequence_group_id: Optional[UUID] = None  # Groups related acquisitions
    parent_source_id: Optional[UUID] = None  # If embedded resource, parent page reference
    
    # Timestamps
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    # Access control
    is_draft: bool = field(default=True)
    
    def __post_init__(self):
        """Validate and post-process source."""
        self.is_draft = (self.case_id is None)
        logger.info(
            f"Source created: id={self.source_id}, type={self.source_type}, "
            f"status={self.status}, draft={self.is_draft}"
        )


# ============================================================================
# Acquisition Entity
# ============================================================================

@dataclass
class Acquisition:
    """Represents a single acquisition attempt for a source."""
    
    acquisition_id: UUID = field(default_factory=uuid4)
    source_id: UUID = field(default_factory=uuid4)
    acquired_by: str = ""  # Investigator ID
    
    acquisition_method: Literal[
        "youtube_transcript",
        "youtube_audio",
        "youtube_video",
        "image_download",
        "pdf_download",
        "ebook_download",
        "audio_file",
        "generic_download",
        "paginated_webpage",
    ] = "generic_download"
    
    timestamp: datetime = field(default_factory=datetime.now)
    duration: Optional[float] = None  # Time taken in seconds
    
    status: Literal[
        "success",
        "failed",
        "partial",
    ] = "success"
    
    error_message: Optional[str] = None
    error_code: Optional[str] = None
    
    file_size: Optional[int] = None  # Bytes downloaded
    file_checksum: Optional[str] = None  # SHA-256 of downloaded content


# ============================================================================
# SourceMetadata Types (Discriminated Union pattern)
# ============================================================================

@dataclass
class VideoMetadata:
    """Metadata for YouTube/video sources."""
    title: Optional[str] = None
    uploader: Optional[str] = None
    duration: Optional[int] = None  # Seconds
    upload_date: Optional[datetime] = None
    resolution: Optional[str] = None  # e.g., "1920x1080"
    platform: str = "youtube"
    
    transcript_available: bool = False
    transcript_language: Optional[str] = None
    transcript_source: Optional[Literal["auto", "manual"]] = None
    audio_extractable: bool = False
    
    content_type_acquired: Optional[Literal["transcript", "audio", "video"]] = None


@dataclass
class ImageMetadata:
    """Metadata for image sources."""
    filename: str = ""
    format: str = ""  # JPEG, PNG, WebP, etc.
    dimensions: Optional[tuple[int, int]] = None  # (width, height)
    date_captured: Optional[datetime] = None
    camera_info: Optional[str] = None
    
    text_extractable_ocr: bool = False
    ocr_language: Optional[str] = None


@dataclass
class DocumentMetadata:
    """Metadata for PDF/document sources."""
    filename: str = ""
    page_count: int = 0
    file_size: int = 0
    format: str = "pdf"
    
    text_extractable: bool = False  # Native text extraction
    text_extractable_ocr: bool = False  # OCR-based extraction
    extraction_method: Optional[Literal["native", "ocr", "native_and_ocr"]] = None


@dataclass
class AudioMetadata:
    """Metadata for audio/extracted audio sources."""
    filename: str = ""
    duration: Optional[int] = None  # Seconds
    format: str = ""  # mp3, wav, m4a, etc.
    bitrate: Optional[int] = None  # bits per second
    sample_rate: Optional[int] = None  # Hz
    
    source_type: Literal["extracted_from_video", "native_audio_file"] = "native_audio_file"
    transcription_ready: bool = False
    suggested_transcription_method: Optional[str] = None


@dataclass
class EbookMetadata:
    """Metadata for e-book sources."""
    title: str = ""
    author: Optional[str] = None
    format: Literal["epub", "kindle", "pdf"] = "epub"
    page_count: int = 0
    
    text_extractable: bool = True
    chapters: Optional[List[str]] = None


@dataclass
class GenericMetadata:
    """Metadata for unknown/generic source types."""
    filename: str = ""
    file_size: int = 0
    format: Optional[str] = None
    custom_fields: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PaginationMetadata:
    """Metadata for paginated web resources."""
    # Pagination Configuration
    url_pattern: str = ""  # Template with {{page_number}} placeholder
    start_page: int = 1
    end_page: Optional[int] = None
    current_page: int = 1
    total_pages_acquired: int = 0
    
    # Stop Conditions
    stop_condition: Optional[Literal["page_limit", "xpath_not_found", "regex_not_matched"]] = None
    stop_value: Optional[str] = None
    
    # Embedded Resources
    embedded_resources_count: int = 0
    embedded_resource_types: List[str] = field(default_factory=list)
    
    # Navigation
    next_page_xpath: Optional[str] = None
    next_page_regex: Optional[str] = None
    
    # Metadata
    page_title: Optional[str] = None
    page_content_hash: Optional[str] = None
    acquisition_attempts: int = 0


# Type alias for discriminated union
SourceMetadata = Union[
    VideoMetadata,
    ImageMetadata,
    DocumentMetadata,
    AudioMetadata,
    EbookMetadata,
    GenericMetadata,
    PaginationMetadata,
]


# ============================================================================
# AcquisitionManifest Entity
# ============================================================================

@dataclass
class AcquisitionManifest:
    """Exportable catalogue of sources for documentation and downstream processing."""
    
    manifest_id: UUID = field(default_factory=uuid4)
    created_timestamp: datetime = field(default_factory=datetime.now)
    created_by: str = ""  # Investigator ID
    
    case_id: Optional[str] = None  # Case-specific or global?
    
    sources: List[Source] = field(default_factory=list)
    source_count: int = 0
    total_size_bytes: int = 0
    manifest_checksum: str = ""  # SHA-256 of JSON


# ============================================================================
# AccessLog Entity
# ============================================================================

@dataclass
class AccessLog:
    """Represents audit trail of source access."""
    
    access_id: UUID = field(default_factory=uuid4)
    source_id: UUID = field(default_factory=uuid4)
    investigator_id: str = ""
    
    access_action: Literal["view", "download", "export"] = "view"
    timestamp: datetime = field(default_factory=datetime.now)
    case_id: Optional[str] = None
    
    ip_address_hash: Optional[str] = None  # SHA-256 hashed
    user_agent: Optional[str] = None
    additional_context: Optional[Dict[str, Any]] = None


# ============================================================================
# Validation Functions
# ============================================================================

def validate_source_status_transition(current_status: str, new_status: str) -> bool:
    """Validate source status transitions."""
    valid_transitions = {
        "draft": ["pending"],
        "pending": ["acquired", "partial", "failed"],
        "acquired": [],  # Terminal state
        "partial": ["pending"],  # Can retry
        "failed": ["pending"],  # Can retry
    }
    return new_status in valid_transitions.get(current_status, [])


def validate_source_integrity(source: Source) -> bool:
    """Validate source has all required fields."""
    if not source.source_id:
        return False
    if not source.original_location:
        return False
    if not source.acquired_by:
        return False
    if source.source_type == "paginated_webpage":
        if source.sequence_number is None or source.sequence_group_id is None:
            return False
    return True


def validate_access_log_integrity(log: AccessLog) -> bool:
    """Validate access log has all required fields."""
    if not log.access_id:
        return False
    if not log.source_id:
        return False
    if not log.investigator_id:
        return False
    return True
