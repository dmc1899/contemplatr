"""
Unit tests for cascade acquisition logic.
"""

import pytest
import sys
from pathlib import Path
from datetime import datetime
from uuid import uuid4

# Add transcriptor to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'transcriptor'))

from acquisition.cascade import (
    cascade_acquire,
    execute_with_exponential_backoff,
    AcquisitionResultBuilder,
    RetryStrategy,
)
from acquisition.adapters.base import AcquisitionResult, ErrorDetails


class MockAdapter:
    """Mock adapter for testing."""
    
    def __init__(self, success=True, attempts_before_success=0):
        self.success = success
        self.attempts_before_success = attempts_before_success
        self.call_count = 0
    
    def acquire_cascade(self, location, storage_path, retry_strategy):
        """Mock acquisition."""
        self.call_count += 1
        
        if self.attempts_before_success > 0 and self.call_count <= self.attempts_before_success:
            raise Exception(f"Simulated failure (attempt {self.call_count})")
        
        if self.success:
            return AcquisitionResult(
                status="acquired",
                content_type_acquired="transcript",
                file_path="/tmp/test.vtt",
                file_size=1024,
                file_checksum="abc123"
            )
        else:
            return AcquisitionResult(
                status="failed",
                error_details=ErrorDetails(
                    error_code="network_error",
                    error_message="Network timeout"
                )
            )


class TestCascadeAcquisition:
    """Test cascade acquisition logic."""
    
    def test_successful_acquisition(self):
        """Test successful cascade acquisition."""
        adapter = MockAdapter(success=True)
        result = cascade_acquire(adapter, "https://youtube.com/watch?v=test", "/tmp/test")
        
        assert result.status == "acquired"
        assert result.content_type_acquired == "transcript"
    
    def test_failed_acquisition(self):
        """Test failed acquisition."""
        adapter = MockAdapter(success=False)
        result = cascade_acquire(adapter, "https://youtube.com/watch?v=test", "/tmp/test")
        
        assert result.status == "failed"
    
    def test_retry_with_exponential_backoff(self):
        """Test exponential backoff retry."""
        adapter = MockAdapter(success=True, attempts_before_success=2)
        retry_strategy = RetryStrategy(max_attempts=3, delays=[0.01, 0.01, 0.01])
        
        result = execute_with_exponential_backoff(
            lambda: adapter.acquire_cascade("https://youtube.com/watch?v=test", "/tmp", retry_strategy),
            retry_strategy
        )
        
        assert result.status == "acquired"
        assert adapter.call_count == 3  # Failed twice, succeeded on third


class TestAcquisitionResultBuilder:
    """Test result builder."""
    
    def test_build_result(self):
        """Test building result."""
        result = (
            AcquisitionResultBuilder()
            .with_status("acquired")
            .with_content_type("transcript")
            .with_file_path("/tmp/test.vtt")
            .with_file_size(1024)
            .build()
        )
        
        assert result.status == "acquired"
        assert result.content_type_acquired == "transcript"
        assert result.file_path == "/tmp/test.vtt"
        assert result.file_size == 1024


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
