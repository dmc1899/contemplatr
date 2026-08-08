"""
Pagination support infrastructure for multi-page acquisitions.

Manages sequences of paginated web resources with tracking,
navigation, resource extraction, and progress monitoring.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime
from uuid import UUID
import logging

from .models import Source, PaginationMetadata

logger = logging.getLogger(__name__)


# ============================================================================
# Configuration Classes
# ============================================================================

@dataclass
class PaginationConfig:
    """Configuration for paginated acquisition."""
    
    url_pattern: str  # e.g., "https://example.com/page?num={page}"
    page_parameter: str = "page"  # Parameter name for page number
    start_page: int = 1  # First page number
    end_page: Optional[int] = None  # Last page (None = unknown, detect via stop_condition)
    
    max_pages: Optional[int] = None  # Safety limit
    
    stop_condition: Optional[str] = None  # "page_not_found", "no_content", "contains_text"
    stop_condition_value: Optional[str] = None  # e.g., "404 Not Found"
    
    delay_between_pages_seconds: float = 1.0  # Rate limiting
    
    extract_embedded_resources: bool = True  # Extract images, links, etc.
    resource_types_to_extract: List[str] = field(
        default_factory=lambda: ["image", "link", "media"]
    )


@dataclass
class PageResult:
    """Result of acquiring a single page."""
    
    page_number: int
    url: str
    status: str  # "acquired", "partial", "failed", "skipped"
    
    file_path: Optional[str] = None
    file_size: int = 0
    content_type: Optional[str] = None  # "html", "json", "xml"
    
    content_hash: Optional[str] = None
    
    embedded_resources: List[Dict[str, Any]] = field(default_factory=list)
    
    errors: List[str] = field(default_factory=list)
    
    acquired_at: Optional[datetime] = None


@dataclass
class PaginationSequenceResult:
    """Result of entire paginated sequence acquisition."""
    
    sequence_id: UUID = field(default_factory=lambda: UUID(int=0))
    source_id: UUID = field(default_factory=lambda: UUID(int=0))
    
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    total_pages_attempted: int = 0
    total_pages_acquired: int = 0
    total_pages_failed: int = 0
    
    page_results: List[PageResult] = field(default_factory=list)
    
    total_resources_extracted: int = 0
    total_bytes: int = 0
    
    sequence_status: str = "completed"  # "completed", "partial", "failed", "truncated"
    stop_reason: Optional[str] = None  # "max_pages_reached", "no_more_content", etc.


# ============================================================================
# Pagination Manager
# ============================================================================

class PaginationManager:
    """
    Manages multi-page acquisition sequences.
    
    Handles:
    - URL template expansion
    - Page navigation
    - Stop condition detection
    - Resource extraction
    - Sequence tracking
    """
    
    def __init__(self):
        """Initialize pagination manager."""
        self.sequences: Dict[UUID, PaginationSequenceResult] = {}
    
    def build_page_url(self, pattern: str, page_number: int, param_name: str = "page") -> str:
        """
        Build URL for specific page.
        
        Args:
            pattern: URL pattern with placeholder, e.g., "https://example.com?p={page}"
            page_number: Page number
            param_name: Parameter name
        
        Returns:
            Expanded URL
        """
        # Support multiple placeholder formats
        url = pattern.replace("{" + param_name + "}", str(page_number))
        url = url.replace(f"{{{param_name}}}", str(page_number))
        
        return url
    
    def create_sequence(
        self,
        source_id: UUID,
        config: PaginationConfig
    ) -> PaginationSequenceResult:
        """
        Create new pagination sequence.
        
        Args:
            source_id: Source this sequence belongs to
            config: Pagination configuration
        
        Returns:
            PaginationSequenceResult (will be populated during acquisition)
        """
        sequence = PaginationSequenceResult(
            source_id=source_id,
            started_at=datetime.now()
        )
        
        logger.info(
            f"Creating pagination sequence {sequence.sequence_id} for source {source_id}: "
            f"url_pattern={config.url_pattern}, max_pages={config.max_pages}"
        )
        
        self.sequences[sequence.sequence_id] = sequence
        return sequence
    
    def record_page_result(
        self,
        sequence_id: UUID,
        page_result: PageResult
    ) -> None:
        """Record acquisition result for a page."""
        if sequence_id in self.sequences:
            sequence = self.sequences[sequence_id]
            sequence.page_results.append(page_result)
            
            sequence.total_pages_attempted += 1
            if page_result.status == "acquired":
                sequence.total_pages_acquired += 1
            elif page_result.status == "failed":
                sequence.total_pages_failed += 1
            
            sequence.total_bytes += page_result.file_size
            sequence.total_resources_extracted += len(page_result.embedded_resources)
            
            logger.debug(
                f"Recorded page {page_result.page_number} for sequence {sequence_id}: "
                f"status={page_result.status}, size={page_result.file_size}, "
                f"resources={len(page_result.embedded_resources)}"
            )
    
    def finalize_sequence(
        self,
        sequence_id: UUID,
        stop_reason: Optional[str] = None
    ) -> Optional[PaginationSequenceResult]:
        """
        Finalize sequence acquisition.
        
        Args:
            sequence_id: Sequence to finalize
            stop_reason: Reason acquisition stopped
        
        Returns:
            Finalized sequence result
        """
        if sequence_id not in self.sequences:
            return None
        
        sequence = self.sequences[sequence_id]
        sequence.completed_at = datetime.now()
        sequence.stop_reason = stop_reason
        
        # Determine overall status
        if sequence.total_pages_failed == 0:
            sequence.sequence_status = "completed"
        elif sequence.total_pages_acquired > 0:
            sequence.sequence_status = "partial"
        else:
            sequence.sequence_status = "failed"
        
        logger.info(
            f"Pagination sequence {sequence_id} finalized: "
            f"acquired={sequence.total_pages_acquired}, "
            f"failed={sequence.total_pages_failed}, "
            f"total_pages={sequence.total_pages_attempted}, "
            f"total_bytes={sequence.total_bytes}, "
            f"resources_extracted={sequence.total_resources_extracted}, "
            f"stop_reason={stop_reason}"
        )
        
        return sequence


# ============================================================================
# Pagination Rule Validator
# ============================================================================

class PaginationRuleValidator:
    """Validates pagination configuration rules."""
    
    @staticmethod
    def validate_url_pattern(pattern: str) -> Tuple[bool, str]:
        """
        Validate URL pattern contains placeholder.
        
        Args:
            pattern: URL pattern
        
        Returns:
            (is_valid, error_message)
        """
        if not pattern:
            return False, "URL pattern is empty"
        
        if "{" not in pattern or "}" not in pattern:
            return False, "URL pattern must contain placeholder like {page}"
        
        return True, ""
    
    @staticmethod
    def validate_pagination_config(config: PaginationConfig) -> Tuple[bool, List[str]]:
        """
        Validate entire pagination configuration.
        
        Args:
            config: Pagination configuration
        
        Returns:
            (is_valid, list_of_errors)
        """
        logger.info(f"Validating pagination configuration: {config.url_pattern}")
        errors = []
        
        # Validate URL pattern
        valid, error = PaginationRuleValidator.validate_url_pattern(config.url_pattern)
        if not valid:
            errors.append(f"URL pattern: {error}")
        
        # Validate page range
        if config.start_page < 1:
            errors.append("start_page must be >= 1")
        
        if config.end_page is not None and config.end_page < config.start_page:
            errors.append("end_page must be >= start_page")
        
        # Validate max_pages
        if config.max_pages is not None and config.max_pages < 1:
            errors.append("max_pages must be >= 1")
        
        # Validate delay
        if config.delay_between_pages_seconds < 0:
            errors.append("delay_between_pages_seconds must be >= 0")
        
        # Validate stop condition
        if config.stop_condition and config.stop_condition not in [
            "page_not_found",
            "no_content",
            "contains_text",
            "max_pages_reached"
        ]:
            errors.append(
                f"Invalid stop_condition: {config.stop_condition}. "
                "Must be one of: page_not_found, no_content, contains_text, max_pages_reached"
            )
        
        is_valid = len(errors) == 0
        if is_valid:
            logger.debug(f"Pagination configuration valid: {len(errors)} errors")
        else:
            logger.warning(f"Pagination configuration invalid: {errors}")
        return is_valid, errors


# ============================================================================
# Resource Extractor (for embedded content)
# ============================================================================

class PaginationResourceExtractor:
    """Extracts embedded resources from paginated pages."""
    
    @staticmethod
    def extract_resources(
        page_content: str,
        resource_types: List[str]
    ) -> List[Dict[str, Any]]:
        """
        Extract embedded resources from page content.
        
        Args:
            page_content: HTML/content of page
            resource_types: Types to extract ("image", "link", "media", etc.)
        
        Returns:
            List of extracted resources
        """
        # Stub implementation - full implementation in Phase 3+
        # Would use BeautifulSoup to parse HTML and extract resources
        
        resources = []
        
        if "image" in resource_types:
            # Extract <img> tags
            # TODO: Implement with beautifulsoup4
            pass
        
        if "link" in resource_types:
            # Extract <a> tags
            # TODO: Implement with beautifulsoup4
            pass
        
        if "media" in resource_types:
            # Extract <video>, <audio> tags
            # TODO: Implement with beautifulsoup4
            pass
        
        return resources


# ============================================================================
# Pagination Storage Manager
# ============================================================================

class PaginationStorageManager:
    """Manages storage of paginated sequence files."""
    
    @staticmethod
    def build_page_storage_path(base_path: str, sequence_id: UUID, page_number: int) -> str:
        """
        Build storage path for a specific page.
        
        Args:
            base_path: Base storage directory
            sequence_id: Sequence identifier
            page_number: Page number
        
        Returns:
            Full path: {base_path}/{sequence_id}/page_{page_number}/content.html
        """
        return f"{base_path}/{sequence_id}/page_{page_number:04d}/content.html"
    
    @staticmethod
    def build_sequence_manifest_path(base_path: str, sequence_id: UUID) -> str:
        """
        Build path for sequence metadata manifest.
        
        Args:
            base_path: Base storage directory
            sequence_id: Sequence identifier
        
        Returns:
            Full path: {base_path}/{sequence_id}/manifest.json
        """
        return f"{base_path}/{sequence_id}/manifest.json"
