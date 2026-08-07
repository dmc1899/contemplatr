"""
Cascade acquisition orchestrator and retry logic.

Core domain logic for attempting content acquisition in priority order:
1. Transcripts/captions (fastest, most accurate for attribution)
2. Audio tracks (enables transcription)
3. Media files (last resort)
"""

import asyncio
import time
from typing import Any, Callable, Optional
from datetime import datetime
import logging

from .adapters.base import (
    AdapterInterface,
    AcquisitionResult,
    ErrorDetails,
    RetryStrategy,
)

logger = logging.getLogger(__name__)


# ============================================================================
# Cascade Acquisition Orchestrator
# ============================================================================

def cascade_acquire(
    adapter: AdapterInterface,
    location: str,
    storage_path: str,
    retry_strategy: Optional[RetryStrategy] = None,
) -> AcquisitionResult:
    """
    Execute cascade acquisition strategy with retry.
    
    Args:
        adapter: Adapter instance for source type
        location: Source URL or file path
        storage_path: Where to save acquired content
        retry_strategy: Retry configuration (optional)
    
    Returns:
        AcquisitionResult with status and metadata
    """
    if retry_strategy is None:
        retry_strategy = RetryStrategy()
    
    logger.info(f"Starting cascade acquisition for {location}")
    
    result = execute_with_exponential_backoff(
        lambda: adapter.acquire_cascade(location, storage_path, retry_strategy),
        retry_strategy,
        operation_name="cascade_acquire"
    )
    
    return result


# ============================================================================
# Retry Strategy Executor
# ============================================================================

def execute_with_exponential_backoff(
    operation: Callable,
    retry_strategy: RetryStrategy,
    operation_name: str = "operation"
) -> AcquisitionResult:
    """
    Execute operation with exponential backoff retry.
    
    Implements 1s → 5s → 30s delay logic between attempts.
    
    Args:
        operation: Callable that returns AcquisitionResult
        retry_strategy: Retry configuration
        operation_name: Name for logging
    
    Returns:
        AcquisitionResult (success or failure after retries)
    """
    last_error: Optional[Exception] = None
    last_result: Optional[AcquisitionResult] = None
    
    for attempt in range(1, retry_strategy.max_attempts + 1):
        try:
            logger.debug(f"{operation_name} - Attempt {attempt}/{retry_strategy.max_attempts}")
            result = operation()
            
            if result.status == "acquired":
                logger.info(f"{operation_name} succeeded on attempt {attempt}")
                return result
            
            last_result = result
            
            # If not acquired and more attempts available, sleep before retry
            if attempt < retry_strategy.max_attempts:
                delay = retry_strategy.delays[attempt - 1] if attempt - 1 < len(retry_strategy.delays) else retry_strategy.delays[-1]
                logger.warning(
                    f"{operation_name} returned status '{result.status}'. "
                    f"Retrying in {delay}s (attempt {attempt + 1})"
                )
                time.sleep(delay)
        
        except Exception as e:
            logger.warning(
                f"{operation_name} - Attempt {attempt} failed: {str(e)}",
                exc_info=True
            )
            last_error = e
            
            # Sleep before next attempt if available
            if attempt < retry_strategy.max_attempts:
                delay = retry_strategy.delays[attempt - 1] if attempt - 1 < len(retry_strategy.delays) else retry_strategy.delays[-1]
                logger.info(f"Retrying in {delay}s (attempt {attempt + 1})")
                time.sleep(delay)
    
    # All retries exhausted
    if last_result and last_result.status == "failed":
        logger.error(f"{operation_name} failed after {retry_strategy.max_attempts} attempts")
        return last_result
    
    logger.error(f"{operation_name} failed with exception: {str(last_error)}")
    
    error_details = ErrorDetails(
        error_code="exhausted_retries",
        error_message=f"Failed after {retry_strategy.max_attempts} attempts: {str(last_error)}",
        retry_possible=True,
        suggested_action="Check network connectivity and try again"
    )
    
    return AcquisitionResult(
        status="failed",
        error_details=error_details
    )


# ============================================================================
# AcquisitionResult Builder
# ============================================================================

class AcquisitionResultBuilder:
    """Builder for constructing AcquisitionResult with all metadata."""
    
    def __init__(self):
        """Initialize empty builder."""
        self._status = "acquired"
        self._content_type = None
        self._file_path = None
        self._file_size = None
        self._file_checksum = None
        self._metadata = None
        self._error_details = None
    
    def with_status(self, status: str) -> "AcquisitionResultBuilder":
        """Set acquisition status."""
        self._status = status
        return self
    
    def with_content_type(self, content_type: str) -> "AcquisitionResultBuilder":
        """Set content type acquired (transcript, audio, video)."""
        self._content_type = content_type
        return self
    
    def with_file_path(self, path: str) -> "AcquisitionResultBuilder":
        """Set storage path."""
        self._file_path = path
        return self
    
    def with_file_size(self, size: int) -> "AcquisitionResultBuilder":
        """Set file size in bytes."""
        self._file_size = size
        return self
    
    def with_file_checksum(self, checksum: str) -> "AcquisitionResultBuilder":
        """Set SHA-256 checksum."""
        self._file_checksum = checksum
        return self
    
    def with_metadata(self, metadata: dict) -> "AcquisitionResultBuilder":
        """Set type-specific metadata."""
        self._metadata = metadata
        return self
    
    def with_error(self, error_details: ErrorDetails) -> "AcquisitionResultBuilder":
        """Set error details."""
        self._error_details = error_details
        return self
    
    def build(self) -> AcquisitionResult:
        """Build and return AcquisitionResult."""
        logger.info(
            f"Building acquisition result: status={self._status}, "
            f"content_type={self._content_type}, size={self._file_size}"
        )
        result = AcquisitionResult(
            status=self._status,
            content_type_acquired=self._content_type,
            file_path=self._file_path,
            file_size=self._file_size,
            file_checksum=self._file_checksum,
            metadata=self._metadata,
            error_details=self._error_details
        )
        if self._file_checksum:
            logger.debug(f"Result checksum: {self._file_checksum}")
        return result
