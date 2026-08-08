# Acquirer: Source Acquisition Service

A production-grade Python library for acquiring diverse multimedia sources with cascade priority on text extraction. Implements the "who said what" attribution strategy for evidence cataloguing and investigative timelines.

## Overview

**Acquirer** is a modular, pluggable acquisition service that:

- ✅ Extracts transcripts & captions from YouTube videos (<30 seconds)
- ✅ Extracts audio from multimedia sources (fallback)
- ✅ Downloads multimedia files (last resort)
- ✅ Implements deduplication with confidence scoring
- ✅ Enforces draft/case-scoped access control
- ✅ Provides immutable audit logging for chain-of-custody
- ✅ Supports paginated web resource acquisition
- ✅ Extensible adapter architecture for new source types

## Quick Start

### Installation

```bash
# Using uv (recommended)
uv sync

# Or with pip
pip install -e .
```

### Basic Usage

```python
from acquirer.adapters.youtube import YouTubeAdapter
from acquirer.cascade import cascade_acquire

adapter = YouTubeAdapter()
result = cascade_acquire(
    adapter=adapter,
    location="https://youtube.com/watch?v=dQw4w9WgXcQ",
    storage_path="/tmp/acquired"
)

if result.status == "acquired":
    print(f"Acquired {result.content_type_acquired}")
    print(f"Path: {result.file_path}")
```

## Core Features

### Cascade Acquisition Strategy

All adapters follow the same 3-step cascade for reliability:

```
Step 1: Text (Transcripts/Captions) → <30 seconds
   ↓ (if not available or fails)
Step 2: Audio (Extracted or native) → <2 minutes
   ↓ (if not available or fails)
Step 3: Media (Full multimedia file) → <3 minutes
   ↓ (if all fail)
Error (with retry guidance)
```

**Benefits**:
- **Fastest**: Transcripts are orders of magnitude faster than video
- **Cheapest**: Text storage << audio << video
- **Most accurate**: Text extraction best for "who said what" attribution
- **Universal**: Works across all source types

### Exponential Backoff Retry

Network resilient with configurable backoff:

```python
from acquirer.cascade import RetryStrategy

strategy = RetryStrategy(
    max_attempts=3,
    delays=[1, 5, 30]  # seconds between attempts
)
```

### Access Control

Flexible workflow with draft mode:

```python
from acquirer.models import Source
from acquirer.access_control import AccessControlEnforcer

# Create draft source (unassociated)
source = Source(case_id=None, acquired_by="INV-001")

# Later: assign to case
source.case_id = "CASE-ABC-123"
```

**Rules**:
- Draft sources: only acquiring investigator can access
- Case-associated: only assigned investigators can access
- Admin override: system admins access all

### Audit Logging

Immutable chain-of-custody:

```python
from acquirer.audit_logging import AuditLogger

logger.log_access(
    source_id=source.source_id,
    investigator_id="INV-001",
    action="download",
    case_id="CASE-ABC-123"
)

# Query audit trail
history = logger.query_source_access_history(source_id)
```

### Deduplication

Prevent duplicate evidence collection:

```python
dedup = DeduplicationOrchestrator(repository)
is_dup, existing_source, confidence = dedup.is_duplicate(
    source, 
    signature,
    threshold=0.85
)
```

## Architecture

### Pluggable Adapters

Source-type-specific adapters:

- **YouTubeAdapter** - Video transcripts & audio extraction
- **ImageAdapter** - Image OCR capability detection
- **PDFAdapter** - Native & OCR text extraction
- **EbookAdapter** - EPUB/Kindle chapter support
- **GenericAdapter** - MIME type detection fallback
- **PaginatedWebpageAdapter** - Multi-page web resources

All extend `AdapterInterface` for consistency.

### Module Organization

```
src/acquirer/
├── models.py                  # Core entities (Source, Acquisition, etc.)
├── cascade.py                 # Cascade orchestrator & retry logic
├── deduplication.py           # Duplicate detection
├── access_control.py          # Authorization enforcement
├── audit_logging.py           # Chain-of-custody tracking
└── adapters/
    ├── base.py               # AdapterInterface & registry
    └── youtube.py            # YouTube implementation
```

## Testing

### Run Tests

```bash
# All tests
uv run pytest tests/ -v

# Unit tests only
uv run pytest tests/unit/ -v

# Integration tests
uv run pytest tests/integration/ -m integration

# With coverage
uv run pytest tests/ --cov=acquirer --cov-report=html
open htmlcov/index.html
```

### Test Structure

```
tests/
├── unit/              # Pure function tests with mocks
├── integration/       # Tests with real services
├── fixtures/          # Test data
└── test_access.py     # Cross-cutting test
```

## Requirements

- Python 3.11+
- Modern uv package manager (or pip)
- ffmpeg (for audio extraction)
- Optional: Tesseract (for OCR capability detection)

## Configuration

### Environment Variables

```bash
# Optional: Configure service endpoints
YOUTUBE_API_KEY=...          # YouTube Data API (fallback)
STORAGE_PATH=/data/acquired  # Default storage location
```

### Project Metadata

See [pyproject.toml](pyproject.toml) for:
- Dependencies
- Pytest configuration
- Build system setup
- Package metadata

## Architecture Principles

This service follows 19 core principles (see [Contemplatr Constitution](../specs/001-source-acquisition/)):

- **Ports & Adapters**: Domain-independent logic with pluggable adapters
- **Cascade Strategy**: Text → Audio → Media priority
- **Exponential Backoff**: Network resilience
- **Draft/Case-Scoped**: Flexible access control
- **Immutable Audit**: Chain-of-custody compliance
- **Type-Specific Metadata**: Discriminated union patterns
- **Deterministic/Probabilistic**: Separation of concerns
- **Cost-Aware**: Text-first strategy for FinOps

## Development

### Add New Adapter

```python
from acquirer.adapters.base import AdapterInterface

class MySourceAdapter(AdapterInterface):
    def detect_capabilities(self, location: str) -> CapabilityReport:
        # Probe what content is available
        pass
    
    def acquire_cascade(self, location, storage_path, retry_strategy=None):
        # Execute 3-step cascade
        pass
    
    def get_deduplication_signature(self, location):
        # Return unique identifier
        pass
    
    def extract_metadata(self, location):
        # Return type-specific metadata
        pass
```

### Register Adapter

```python
from acquirer.adapters.base import get_registry

registry = get_registry()
registry.register("my_source_type", MySourceAdapter)
```

## Specification & Design

Full specification documents:
- [Feature Spec](../specs/001-source-acquisition/spec.md)
- [Implementation Plan](../specs/001-source-acquisition/plan.md)
- [Data Model](../specs/001-source-acquisition/data-model.md)
- [Adapter Contracts](../specs/001-source-acquisition/contracts/)
- [Tasks Breakdown](../specs/001-source-acquisition/tasks.md)

## License

Copyright (c) 2026 Contemplatr. All rights reserved.

## Author

Darragh McConville <dmc1899@googlemail.com>
