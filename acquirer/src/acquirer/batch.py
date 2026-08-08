"""
Batch acquisition orchestration for processing multiple sources.

Coordinates acquisition of 10+ sources with per-source status tracking,
progress callbacks, and error aggregation for efficient bulk processing.
"""

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional
from datetime import datetime
from uuid import UUID
import logging

from .cascade import cascade_acquire, AcquisitionResult
from .models import Source, Acquisition

logger = logging.getLogger(__name__)


# ============================================================================
# Configuration Classes
# ============================================================================

@dataclass
class BatchProgress:
    """Current progress of batch acquisition."""
    
    total_sources: int = 0
    sources_attempted: int = 0
    sources_acquired: int = 0
    sources_partial: int = 0
    sources_failed: int = 0
    
    total_bytes_acquired: int = 0
    total_time_seconds: float = 0.0
    
    current_source_index: int = 0
    current_source_id: Optional[UUID] = None
    current_status: Optional[str] = None  # "pending", "acquired", "failed"
    
    start_time: Optional[datetime] = None
    last_update: Optional[datetime] = None


@dataclass
class BatchAcquisitionResult:
    """Result of batch acquisition."""
    
    batch_id: UUID = field(default_factory=lambda: UUID(int=0))
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    total_sources: int = 0
    acquired_sources: int = 0
    partial_sources: int = 0
    failed_sources: int = 0
    
    per_source_results: Dict[UUID, AcquisitionResult] = field(default_factory=dict)
    
    total_bytes: int = 0
    total_time_seconds: float = 0.0
    
    batch_status: str = "completed"  # "completed", "partial", "failed", "cancelled"
    error_summary: Optional[str] = None


# ============================================================================
# Batch Acquisition Orchestrator
# ============================================================================

class BatchAcquisitionOrchestrator:
    """
    Orchestrates cascade acquisition for multiple sources.
    
    Coordinates 10+ sources with:
    - Per-source status tracking
    - Progress callbacks
    - Error aggregation
    - Parallel/sequential processing options
    """
    
    def __init__(self, adapter_registry: "AdapterRegistry"):
        """Initialize orchestrator with adapter registry."""
        logger.info("Initializing BatchAcquisitionOrchestrator")
        self.adapter_registry = adapter_registry
        self.batch_results: Dict[UUID, BatchAcquisitionResult] = {}
    
    def acquire_batch(
        self,
        sources: List[Source],
        storage_base_path: str,
        parallel: bool = False,
        progress_callback: Optional[Callable[[BatchProgress], None]] = None
    ) -> BatchAcquisitionResult:
        """
        Acquire multiple sources in batch.
        
        Args:
            sources: List of Source objects to acquire
            storage_base_path: Base directory for all acquisitions
            parallel: Whether to process in parallel (not implemented yet)
            progress_callback: Optional callback for progress updates
        
        Returns:
            BatchAcquisitionResult with per-source results
        """
        logger.info(f"Starting batch acquisition for {len(sources)} sources to {storage_base_path}")
        
        batch_result = BatchAcquisitionResult(
            started_at=datetime.now(),
            total_sources=len(sources)
        )
        
        progress = BatchProgress(total_sources=len(sources))
        logger.debug(f"Batch configuration: parallel={parallel}, callback={'enabled' if progress_callback else 'disabled'}")
        
        # Sequential processing (TODO: parallel support)
        for idx, source in enumerate(sources):
            progress.current_source_index = idx
            progress.current_source_id = source.source_id
            progress.current_status = "pending"
            progress.last_update = datetime.now()
            logger.debug(f"Processing source [{idx + 1}/{len(sources)}]: {source.source_id} (type={source.source_type})")
            
            if progress_callback:
                progress_callback(progress)
            
            # Acquire single source
            try:
                adapter = self.adapter_registry.get_adapter(source.source_type)
                result = cascade_acquire(
                    adapter,
                    source.original_location,
                    f"{storage_base_path}/{source.source_id}"
                )
                
                batch_result.per_source_results[source.source_id] = result
                
                # Update progress
                if result.status == "acquired":
                    progress.sources_acquired += 1
                    progress.current_status = "acquired"
                elif result.status == "partial":
                    progress.sources_partial += 1
                    progress.current_status = "partial"
                elif result.status == "failed":
                    progress.sources_failed += 1
                    progress.current_status = "failed"
                
                progress.sources_attempted += 1
                
                if result.file_size:
                    progress.total_bytes_acquired += result.file_size
                
                logger.info(
                    f"Batch acquisition [{idx + 1}/{len(sources)}]: "
                    f"{source.source_id} -> {result.status} "
                    f"(content={result.content_type_acquired}, size={result.file_size} bytes)"
                )
            
            except Exception as e:
                logger.error(f"Batch acquisition error for {source.source_id}: {str(e)}")
                progress.sources_failed += 1
                progress.sources_attempted += 1
                progress.current_status = "failed"
                
                batch_result.per_source_results[source.source_id] = AcquisitionResult(
                    status="failed",
                    error_details={"error_code": "orchestration_error", "message": str(e)}
                )
            
            if progress_callback:
                progress_callback(progress)
        
        # Finalize results
        batch_result.completed_at = datetime.now()
        batch_result.acquired_sources = progress.sources_acquired
        batch_result.partial_sources = progress.sources_partial
        batch_result.failed_sources = progress.sources_failed
        batch_result.total_bytes = progress.total_bytes_acquired
        
        if batch_result.completed_at and batch_result.started_at:
            batch_result.total_time_seconds = (
                batch_result.completed_at - batch_result.started_at
            ).total_seconds()
        
        # Determine batch status
        if batch_result.failed_sources == 0:
            batch_result.batch_status = "completed"
        elif batch_result.acquired_sources > 0:
            batch_result.batch_status = "partial"
        else:
            batch_result.batch_status = "failed"
        
        logger.info(
            f"Batch acquisition complete: "
            f"acquired={batch_result.acquired_sources}, "
            f"partial={batch_result.partial_sources}, "
            f"failed={batch_result.failed_sources}, "
            f"total_bytes={batch_result.total_bytes}, "
            f"time={batch_result.total_time_seconds:.2f}s"
        )
        
        self.batch_results[batch_result.batch_id] = batch_result
        return batch_result
    
    def get_batch_result(self, batch_id: UUID) -> Optional[BatchAcquisitionResult]:
        """Retrieve results for a batch."""
        return self.batch_results.get(batch_id)


# ============================================================================
# Result Tracking
# ============================================================================

class BatchResultTracker:
    """Tracks results of batch acquisitions over time."""
    
    def __init__(self):
        """Initialize tracker."""
        self.results: List[BatchAcquisitionResult] = []
    
    def record_result(self, result: BatchAcquisitionResult) -> None:
        """Record batch result."""
        self.results.append(result)
    
    def get_summary_statistics(self) -> Dict[str, Any]:
        """Get summary statistics across all batches."""
        if not self.results:
            return {}
        
        total_sources = sum(r.total_sources for r in self.results)
        total_acquired = sum(r.acquired_sources for r in self.results)
        total_failed = sum(r.failed_sources for r in self.results)
        total_bytes = sum(r.total_bytes for r in self.results)
        total_time = sum(r.total_time_seconds for r in self.results)
        
        return {
            "batches_processed": len(self.results),
            "total_sources": total_sources,
            "total_acquired": total_acquired,
            "total_failed": total_failed,
            "acquisition_success_rate": (
                total_acquired / total_sources if total_sources > 0 else 0
            ),
            "total_bytes_acquired": total_bytes,
            "total_time_seconds": total_time,
            "average_time_per_source": (
                total_time / total_sources if total_sources > 0 else 0
            ),
        }
    
    def get_failed_sources(self) -> List[Dict[str, Any]]:
        """Get all failed sources across batches."""
        failed = []
        for batch in self.results:
            for source_id, result in batch.per_source_results.items():
                if result.status == "failed":
                    failed.append({
                        "source_id": source_id,
                        "error": result.error_details
                    })
        return failed
