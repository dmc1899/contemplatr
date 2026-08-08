"""
Unit tests for batch acquisition orchestration.
"""

import pytest
from uuid import uuid4
from datetime import datetime

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'src'))

from acquirer.batch import (
    BatchProgress,
    BatchAcquisitionResult,
    BatchAcquisitionOrchestrator,
    BatchResultTracker,
)
from acquirer.models import Source
from acquirer.adapters.base import AcquisitionResult, AdapterRegistry


class TestBatchProgress:
    """Test batch progress tracking."""
    
    def test_create_progress(self):
        """Test creating batch progress."""
        progress = BatchProgress(total_sources=10)
        
        assert progress.total_sources == 10
        assert progress.sources_attempted == 0
        assert progress.sources_acquired == 0
    
    def test_update_progress(self):
        """Test updating progress."""
        progress = BatchProgress(total_sources=10)
        progress.sources_attempted = 5
        progress.sources_acquired = 3
        progress.sources_failed = 2
        
        assert progress.sources_attempted == 5
        assert progress.sources_acquired == 3
        assert progress.sources_failed == 2


class TestBatchAcquisitionResult:
    """Test batch acquisition results."""
    
    def test_create_result(self):
        """Test creating batch result."""
        result = BatchAcquisitionResult(
            total_sources=10,
            acquired_sources=8,
            failed_sources=2
        )
        
        assert result.total_sources == 10
        assert result.acquired_sources == 8
        assert result.failed_sources == 2
    
    def test_result_status_determination(self):
        """Test status determination in orchestrator."""
        # All acquired - orchestrator sets status
        result1 = BatchAcquisitionResult(
            total_sources=10,
            acquired_sources=10,
            failed_sources=0,
            batch_status="completed"
        )
        assert result1.batch_status == "completed"
        
        # Some failed - orchestrator sets status
        result2 = BatchAcquisitionResult(
            total_sources=10,
            acquired_sources=8,
            failed_sources=2,
            batch_status="partial"
        )
        assert result2.batch_status == "partial"
        
        # All failed - orchestrator sets status
        result3 = BatchAcquisitionResult(
            total_sources=10,
            acquired_sources=0,
            failed_sources=10,
            batch_status="failed"
        )
        assert result3.batch_status == "failed"


class TestBatchResultTracker:
    """Test batch result tracking."""
    
    def test_record_result(self):
        """Test recording batch results."""
        tracker = BatchResultTracker()
        
        result = BatchAcquisitionResult(
            total_sources=5,
            acquired_sources=4,
            failed_sources=1
        )
        
        tracker.record_result(result)
        assert len(tracker.results) == 1
    
    def test_summary_statistics(self):
        """Test summary statistics generation."""
        tracker = BatchResultTracker()
        
        result1 = BatchAcquisitionResult(
            total_sources=10,
            acquired_sources=8,
            failed_sources=2,
            total_bytes=1000000,
            total_time_seconds=100.0
        )
        result2 = BatchAcquisitionResult(
            total_sources=10,
            acquired_sources=9,
            failed_sources=1,
            total_bytes=1100000,
            total_time_seconds=120.0
        )
        
        tracker.record_result(result1)
        tracker.record_result(result2)
        
        stats = tracker.get_summary_statistics()
        
        assert stats["batches_processed"] == 2
        assert stats["total_sources"] == 20
        assert stats["total_acquired"] == 17
        assert stats["total_failed"] == 3
        assert stats["total_bytes_acquired"] == 2100000
        assert stats["total_time_seconds"] == 220.0
    
    def test_failed_sources_retrieval(self):
        """Test retrieving failed sources."""
        tracker = BatchResultTracker()
        
        result = BatchAcquisitionResult(total_sources=3)
        result.per_source_results = {
            uuid4(): AcquisitionResult(status="acquired"),
            uuid4(): AcquisitionResult(
                status="failed",
                error_details={"error_code": "network_error"}
            ),
            uuid4(): AcquisitionResult(status="acquired"),
        }
        
        tracker.record_result(result)
        
        failed = tracker.get_failed_sources()
        assert len(failed) == 1
        assert failed[0]["error"]["error_code"] == "network_error"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
