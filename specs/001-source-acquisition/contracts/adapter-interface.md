"""
Adapter Interface Contract

Defines the interface that all source-type-specific adapters must implement.
This contract ensures pluggable cascade acquisition logic for any source type.
"""

# Base Adapter Interface (Pseudo-code documentation)
# Actual implementation uses Python ABC + Protocol for type safety

class AdapterInterface:
    """
    Abstract base for all source-type-specific adapters.
    
    Each adapter implements cascade acquisition strategy:
    1. Detect capabilities (what content types are available?)
    2. Acquire cascade (attempt content in priority order)
    3. Handle deduplication (what makes this source unique?)
    4. Extract metadata (what should investigators know?)
    """

    def detect_capabilities(self, location: str) -> CapabilityReport:
        """
        Probe source location to determine what content types are available.
        
        Returns:
            CapabilityReport:
                - transcript_available: bool
                - audio_extractable: bool
                - video_available: bool
                - text_extractable: bool (for PDFs, images)
                - format: str (detected format)
                - size_estimate: int (estimated bytes, optional)
        
        Raises:
            SourceNotFound: Location does not exist or is inaccessible
            AuthenticationRequired: Source requires authentication
            RegionBlocked: Source is geographically blocked
        """
        pass

    def acquire_cascade(
        self,
        location: str,
        storage_path: str,
        retry_strategy: RetryStrategy = DEFAULT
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
            AcquisitionResult:
                - status: "acquired" | "partial" | "failed"
                - content_type_acquired: "transcript" | "audio" | "video" | None
                - file_path: str (where content stored)
                - file_size: int (bytes)
                - file_checksum: str (SHA-256)
                - metadata: SourceMetadata (type-specific)
                - error_details: ErrorDetails (if failed)
        
        Raises:
            StorageFull: Not enough disk space
            InvalidFormat: Source format not supported
        """
        pass

    def get_deduplication_signature(self, location: str) -> DeduplicationSignature:
        """
        Generate a unique signature for deduplication detection.
        
        Returns hashable tuple that identifies this source uniquely per type:
        - YouTube: (source="youtube", upload_datetime)
        - PDF: (source="pdf", sha256_of_content)
        - Image: (source="image", filename, dimensions, date_captured)
        
        Returns:
            DeduplicationSignature:
                - fields: dict (adapter-specific fields)
                - confidence: "very_high" | "high" | "medium" (probability of true duplicate)
        """
        pass

    def extract_metadata(self, location: str) -> SourceMetadata:
        """
        Extract metadata relevant to investigators.
        
        For YouTube: title, uploader, duration, captions language
        For PDF: page count, text extractability, native vs. OCR
        For Image: dimensions, camera info, OCR capability
        
        Returns:
            SourceMetadata: Type-specific metadata object
        """
        pass

    # Pagination Support (NEW - Optional for adapters supporting paginated resources)
    
    def supports_pagination(self) -> bool:
        """
        Indicates whether this adapter supports paginated acquisition.
        
        Returns:
            bool: True if adapter can handle paginated_webpage sources, False otherwise
        
        Default implementation: return False
        """
        return False

    def validate_pagination_config(
        self,
        url_pattern: str,
        pagination_rules: dict
    ) -> (bool, Optional[str]):
        """
        Validate pagination configuration before acquisition begins.
        
        Args:
            url_pattern: URL template with {{page_number}} placeholder
            pagination_rules: Dict with keys:
                - start_page: int (first page number, default: 1)
                - end_page: Optional[int] (last page, None = auto-detect)
                - max_pages: int (safety limit, default: 1000)
                - next_page_xpath: XPath to next page link
                - next_page_regex: Regex pattern for next page URL
                - stop_condition: "page_limit" | "xpath_not_found" | "regex_not_matched"
                - embedded_resource_selectors: dict (CSS/XPath for images, PDFs, etc.)
        
        Returns:
            (is_valid: bool, error_message: Optional[str])
        
        Raises: None (returns error instead)
        """
        return (True, None)  # Default: valid

    def acquire_paginated_sequence(
        self,
        url_pattern: str,
        storage_path: str,
        pagination_rules: dict,
        retry_strategy: RetryStrategy = DEFAULT,
        progress_callback: Optional[Callable] = None
    ) -> PaginatedAcquisitionResult:
        """
        Execute cascade acquisition for paginated web resources.
        
        For each page in sequence:
        1. Download page HTML
        2. Extract embedded resources (images, PDFs, etc.) using selectors
        3. For each resource, apply cascade strategy (transcript → audio → media)
        4. Store each page and resource with sequence_number and sequence_group_id
        5. Support resumable acquisition if interrupted
        
        Args:
            url_pattern: Template like "https://example.com/page/{{page_number}}.html"
            storage_path: Directory where all pages/resources stored
            pagination_rules: Configuration dict (see validate_pagination_config)
            retry_strategy: Backoff configuration
            progress_callback: Optional callable(current_page, total_pages, resources_extracted)
        
        Returns:
            PaginatedAcquisitionResult:
                - sequence_group_id: UUID (groups all pages)
                - total_pages_attempted: int
                - total_pages_acquired: int
                - total_resources_extracted: int
                - pages_results: List[PageAcquisitionResult] (per-page details)
                - error_details: Optional[ErrorDetails] (if partial failure)
        
        Raises:
            InvalidPaginationConfig: Pagination rules validation failed
            StorageFull: Not enough disk space for sequence
        """
        pass


class PaginatedAcquisitionResult:
    """Result of paginated sequence acquisition"""
    sequence_group_id: UUID                         # Groups all pages in sequence
    total_pages_attempted: int                      # How many pages attempted
    total_pages_acquired: int                       # How many succeeded
    total_resources_extracted: int                  # Total images/PDFs extracted
    total_size_bytes: int                           # Total bytes downloaded
    
    pages_results: List['PageAcquisitionResult']    # Per-page details
    
    status: Literal["acquired", "partial", "failed"] # Overall status
    error_details: Optional[ErrorDetails]            # If failed/partial


class PageAcquisitionResult:
    """Result for single page in paginated sequence"""
    page_number: int                                # Position in sequence (1-based)
    page_url: str                                   # Actual URL acquired
    status: Literal["acquired", "partial", "failed"]
    
    stored_page_path: Optional[str]                 # HTML saved locally
    embedded_resources: List['EmbeddedResourceResult']
    
    page_metadata: Optional[dict]                   # Page-specific info
    error_details: Optional[ErrorDetails]
    

class EmbeddedResourceResult:
    """Result for image/resource extracted from a page"""
    resource_url: str                               # Original URL
    stored_path: str                                # Where saved
    resource_type: Literal["image", "pdf", "text", "media"]
    content_type_acquired: Optional[Literal["transcript", "audio", "video"]]
    file_size: int
    status: Literal["acquired", "failed"]



    """Configuration for exponential backoff retry logic"""
    max_attempts: int = 3
    delays: List[int] = [1, 5, 30]  # Seconds between attempts
    backoff_multiplier: float = 1.0  # Linear backoff (not exponential in this case)


class CapabilityReport:
    """Result of capability detection probe"""
    transcript_available: bool
    transcript_language: Optional[str]
    audio_extractable: bool
    video_available: bool
    text_extractable: bool
    format: str
    size_estimate: Optional[int]


class AcquisitionResult:
    """Result of cascade acquisition attempt"""
    status: Literal["acquired", "partial", "failed"]
    content_type_acquired: Optional[Literal["transcript", "audio", "video"]]
    file_path: Optional[str]
    file_size: Optional[int]
    file_checksum: Optional[str]  # SHA-256
    metadata: Optional[SourceMetadata]
    error_details: Optional[ErrorDetails]


class ErrorDetails:
    """Specific error information from acquisition failure"""
    error_code: str  # e.g., "network_error", "region_blocked", "auth_required"
    error_message: str  # Human-readable description
    retry_possible: bool  # Can this be retried?
    suggested_action: str  # What should investigator do?


class DeduplicationSignature:
    """Identifier for duplicate detection"""
    fields: dict[str, Any]  # Adapter-specific fields
    confidence: Literal["very_high", "high", "medium"]  # Probability of true duplicate


# Adapter Registry Pattern
class AdapterRegistry:
    """
    Central registry mapping source types to adapter implementations.
    Enables pluggable architecture and easy addition of new source types.
    """
    
    def register(self, source_type: str, adapter_class: Type[AdapterInterface]):
        """Register adapter for source type"""
        pass
    
    def get_adapter(self, source_type: str) -> AdapterInterface:
        """Get adapter for source type; raises KeyError if unknown"""
        pass
    
    def supports(self, source_type: str) -> bool:
        """Check if adapter exists for source type"""
        pass


# Adapter Implementations

class YouTubeAdapter(AdapterInterface):
    """YouTube-specific acquisition: transcript → audio → video"""
    # Implementation details in tasks.md


class ImageAdapter(AdapterInterface):
    """Image acquisition: OCR detection + download"""
    # Implementation details in tasks.md


class PDFAdapter(AdapterInterface):
    """PDF acquisition: text extraction detection + download"""
    # Implementation details in tasks.md


class EbookAdapter(AdapterInterface):
    """E-book acquisition: chapter extraction + download"""
    # Implementation details in tasks.md


class AudioAdapter(AdapterInterface):
    """Audio file acquisition: store with transcription-ready flag"""
    # Implementation details in tasks.md


class GenericAdapter(AdapterInterface):
    """Fallback adapter for unknown source types"""
    # Implementation details in tasks.md
