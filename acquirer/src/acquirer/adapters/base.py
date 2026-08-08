"""
Base adapter interface and registry for source-type-specific acquisition logic.

All source adapters implement this interface to provide cascade acquisition
with support for transcripts → audio → media fallback strategy.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Literal, Optional, Type
from uuid import UUID, uuid4


# ============================================================================
# Configuration Classes
# ============================================================================

@dataclass
class RetryStrategy:
    """Configuration for exponential backoff retry logic."""
    max_attempts: int = 3
    delays: List[int] = field(default_factory=lambda: [1, 5, 30])  # Seconds
    backoff_multiplier: float = 1.0


@dataclass
class CapabilityReport:
    """Result of capability detection probe."""
    transcript_available: bool = False
    transcript_language: Optional[str] = None
    audio_extractable: bool = False
    video_available: bool = False
    text_extractable: bool = False
    format: str = ""
    size_estimate: Optional[int] = None


@dataclass
class ErrorDetails:
    """Specific error information from acquisition failure."""
    error_code: str = ""  # e.g., "network_error", "region_blocked", "auth_required"
    error_message: str = ""  # Human-readable description
    retry_possible: bool = False  # Can this be retried?
    suggested_action: str = ""  # What should investigator do?


@dataclass
class AcquisitionResult:
    """Result of cascade acquisition attempt."""
    status: Literal["acquired", "partial", "failed"] = "acquired"
    content_type_acquired: Optional[Literal["transcript", "audio", "video"]] = None
    file_path: Optional[str] = None
    file_size: Optional[int] = None
    file_checksum: Optional[str] = None  # SHA-256
    metadata: Optional[Dict[str, Any]] = None
    error_details: Optional[ErrorDetails] = None


@dataclass
class DeduplicationSignature:
    """Identifier for duplicate detection."""
    fields: Dict[str, Any] = field(default_factory=dict)
    confidence: Literal["very_high", "high", "medium"] = "medium"


# ============================================================================
# Paginated Acquisition Result Classes
# ============================================================================

@dataclass
class EmbeddedResourceResult:
    """Result for image/resource extracted from a page."""
    resource_url: str = ""
    stored_path: str = ""
    resource_type: Literal["image", "pdf", "text", "media"] = "image"
    content_type_acquired: Optional[Literal["transcript", "audio", "video"]] = None
    file_size: int = 0
    status: Literal["acquired", "failed"] = "acquired"


@dataclass
class PageAcquisitionResult:
    """Result for single page in paginated sequence."""
    page_number: int = 0
    page_url: str = ""
    status: Literal["acquired", "partial", "failed"] = "acquired"
    
    stored_page_path: Optional[str] = None
    embedded_resources: List[EmbeddedResourceResult] = field(default_factory=list)
    
    page_metadata: Optional[Dict[str, Any]] = None
    error_details: Optional[ErrorDetails] = None


@dataclass
class PaginatedAcquisitionResult:
    """Result of paginated sequence acquisition."""
    sequence_group_id: UUID = field(default_factory=uuid4)
    total_pages_attempted: int = 0
    total_pages_acquired: int = 0
    total_resources_extracted: int = 0
    total_size_bytes: int = 0
    
    pages_results: List[PageAcquisitionResult] = field(default_factory=list)
    
    status: Literal["acquired", "partial", "failed"] = "acquired"
    error_details: Optional[ErrorDetails] = None


# ============================================================================
# Base Adapter Interface
# ============================================================================

class AdapterInterface(ABC):
    """
    Abstract base for all source-type-specific adapters.
    
    Each adapter implements cascade acquisition strategy:
    1. Detect capabilities (what content types are available?)
    2. Acquire cascade (attempt content in priority order)
    3. Handle deduplication (what makes this source unique?)
    4. Extract metadata (what should investigators know?)
    """

    @abstractmethod
    def detect_capabilities(self, location: str) -> CapabilityReport:
        """
        Probe source location to determine what content types are available.
        
        Args:
            location: Source URL or file path
        
        Returns:
            CapabilityReport with detected capabilities
        
        Raises:
            SourceNotFound: Location does not exist or is inaccessible
            AuthenticationRequired: Source requires authentication
            RegionBlocked: Source is geographically blocked
        """
        pass

    @abstractmethod
    def acquire_cascade(
        self,
        location: str,
        storage_path: str,
        retry_strategy: RetryStrategy = None
    ) -> AcquisitionResult:
        """
        Execute cascade acquisition strategy for this source type.
        
        Attempts content acquisition in order:
        1. Transcript/captions (if available) → fastest, most accurate
        2. Audio extraction (if available) → enables transcription
        3. Full media download → last resort
        
        Args:
            location: Source URL or file path
            storage_path: Where to save acquired content
            retry_strategy: Backoff configuration (1s, 5s, 30s default)
        
        Returns:
            AcquisitionResult with status and metadata
        
        Raises:
            StorageFull: Not enough disk space
            InvalidFormat: Source format not supported
        """
        pass

    @abstractmethod
    def get_deduplication_signature(self, location: str) -> DeduplicationSignature:
        """
        Generate a unique signature for deduplication detection.
        
        Returns hashable tuple that identifies this source uniquely per type:
        - YouTube: (source="youtube", upload_datetime)
        - PDF: (source="pdf", sha256_of_content)
        - Image: (source="image", filename, dimensions, date_captured)
        
        Args:
            location: Source URL or file path
        
        Returns:
            DeduplicationSignature with confidence level
        """
        pass

    @abstractmethod
    def extract_metadata(self, location: str) -> Dict[str, Any]:
        """
        Extract metadata relevant to investigators.
        
        For YouTube: title, uploader, duration, captions language
        For PDF: page count, text extractability, native vs. OCR
        For Image: dimensions, camera info, OCR capability
        
        Args:
            location: Source URL or file path
        
        Returns:
            SourceMetadata: Type-specific metadata object
        """
        pass

    # Optional Pagination Support
    
    def supports_pagination(self) -> bool:
        """
        Indicates whether this adapter supports paginated acquisition.
        
        Returns:
            bool: True if adapter can handle paginated_webpage sources, False otherwise
        """
        return False

    def validate_pagination_config(
        self,
        url_pattern: str,
        pagination_rules: Dict[str, Any]
    ) -> tuple[bool, Optional[str]]:
        """
        Validate pagination configuration before acquisition begins.
        
        Args:
            url_pattern: URL template with {{page_number}} placeholder
            pagination_rules: Dict with configuration keys
        
        Returns:
            (is_valid: bool, error_message: Optional[str])
        """
        return (True, None)

    def acquire_paginated_sequence(
        self,
        url_pattern: str,
        storage_path: str,
        pagination_rules: Dict[str, Any],
        retry_strategy: RetryStrategy = None,
        progress_callback: Optional[Callable] = None
    ) -> PaginatedAcquisitionResult:
        """
        Execute cascade acquisition for paginated web resources.
        
        Args:
            url_pattern: Template like "https://example.com/page/{{page_number}}.html"
            storage_path: Directory where all pages/resources stored
            pagination_rules: Configuration dict
            retry_strategy: Backoff configuration
            progress_callback: Optional callable(current_page, total_pages, resources_extracted)
        
        Returns:
            PaginatedAcquisitionResult with all details
        
        Raises:
            InvalidPaginationConfig: Pagination rules validation failed
            StorageFull: Not enough disk space for sequence
        """
        raise NotImplementedError("This adapter does not support pagination")


# ============================================================================
# Adapter Registry
# ============================================================================

class AdapterRegistry:
    """Registry for managing source-type-specific adapters."""
    
    def __init__(self):
        """Initialize empty registry."""
        self._adapters: Dict[str, Type[AdapterInterface]] = {}
        import logging
        self.logger = logging.getLogger(__name__)
        self.logger.debug("Initializing AdapterRegistry")
    
    def register(self, source_type: str, adapter_class: Type[AdapterInterface]) -> None:
        """
        Register an adapter for a source type.
        
        Args:
            source_type: Type identifier (e.g., "youtube_video", "image", "pdf")
            adapter_class: Adapter class extending AdapterInterface
        """
        if not issubclass(adapter_class, AdapterInterface):
            raise TypeError(f"{adapter_class} must extend AdapterInterface")
        self._adapters[source_type] = adapter_class
        self.logger.info(f"Registered adapter for source type '{source_type}': {adapter_class.__name__}")
    
    def get_adapter(self, source_type: str) -> AdapterInterface:
        """
        Get an adapter instance for a source type.
        
        Args:
            source_type: Type identifier
        
        Returns:
            Instantiated adapter
        
        Raises:
            KeyError: Source type not registered
        """
        if source_type not in self._adapters:
            self.logger.error(f"No adapter registered for source type: {source_type}")
            raise KeyError(f"No adapter registered for source type: {source_type}")
        self.logger.debug(f"Retrieving adapter instance for source type: {source_type}")
        return self._adapters[source_type]()
    
    def supports(self, source_type: str) -> bool:
        """
        Check if adapter exists for source type.
        
        Args:
            source_type: Type identifier
        
        Returns:
            bool: True if registered, False otherwise
        """
        is_supported = source_type in self._adapters
        self.logger.debug(f"Checking adapter support for '{source_type}': {is_supported}")
        return is_supported
    
    def list_supported_types(self) -> List[str]:
        """Get list of registered source types."""
        types = list(self._adapters.keys())
        self.logger.info(f"Listing supported adapters: {types}")
        return types


# Global registry instance
_adapter_registry = AdapterRegistry()


def get_registry() -> AdapterRegistry:
    """Get the global adapter registry."""
    return _adapter_registry
