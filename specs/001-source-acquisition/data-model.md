# Data Model: Source Acquisition

**Phase**: 1 (Design & Contracts)  
**Completed**: 2026-08-07

---

## Entity Relationship Diagram

```
┌─────────────┐         ┌──────────────┐       ┌──────────────┐
│   Source    │         │ Acquisition  │       │   Metadata   │
├─────────────┤         ├──────────────┤       ├──────────────┤
│ source_id   │────┬────│ acq_id       │       │ VideoMetadata│
│ case_id     │    │    │ source_id────┼───────│ ImageMetadata│
│ source_type │    │    │ acquired_by  │       │DocumentMetad│
│ status      │    │    │ method       │       │AudioMetadata │
│ metadata    │◄───┘    │ timestamp    │       └──────────────┘
│ created_at  │         │ duration     │
└─────────────┘         │ status       │
       │                │ error_msg    │
       │                └──────────────┘
       │
       │         ┌──────────────────┐
       │         │  AcquisitionMan. │
       └────────►├──────────────────┤
                 │ manifest_id      │
                 │ created_at       │
                 │ created_by       │
                 │ sources[]        │
                 │ source_count     │
                 │ total_size       │
                 └──────────────────┘

       ┌─────────────┐
       │  AccessLog  │
       ├─────────────┤
       │ access_id   │
       │ source_id───┼──────┐
       │ inv_id      │      │
       │ action      │      ├──► Source audit trail
       │ timestamp   │      │    (view/download/export)
       │ case_id     │      │
       │ ip_hash     │      │
       └─────────────┘      │
                            └──────────────────
```

---

## Entities

### Source

**Purpose**: Core entity representing an acquired piece of multimedia evidence

**Fields**:
```python
@dataclass
class Source:
    source_id: UUID                                  # Unique identifier
    case_id: Optional[str]                          # Case association (NULL = draft mode)
    source_type: Literal[                           # Type of source
        "youtube_video",
        "image",
        "pdf",
        "ebook",
        "audio_file",
        "generic",
        "paginated_webpage"
    ]
    original_location: str                          # URL or file path (provenance)
    local_storage_path: str                         # Filesystem path to downloaded content
    
    acquisition_timestamp: datetime                 # When acquired
    acquired_by: str                                # Investigator ID
    
    status: Literal[                                # Acquisition status
        "draft",                                    # Created but not yet finalized
        "pending",                                  # Acquisition in progress
        "acquired",                                 # Successfully acquired
        "partial",                                  # Partial acquisition (e.g., transcript but not video)
        "failed",                                   # All acquisition attempts failed
    ]
    
    content_type_acquired: Optional[                # What was actually acquired
        Literal["transcript", "audio", "video"]
    ]
    
    metadata: SourceMetadata                        # Type-specific metadata
    
    # Sequence/Pagination Support (NEW)
    sequence_number: Optional[int]                  # Position in paginated sequence (1-based)
    sequence_group_id: Optional[UUID]               # Groups related acquisitions from same paginated resource
    parent_source_id: Optional[UUID]                # If embedded resource, parent page reference
    
    # Timestamps
    created_at: datetime
    updated_at: datetime
    
    # Access control
    is_draft: bool = Field(default_factory=lambda: case_id is None)
```

**Validation Rules**:
- `source_id` must be UUID v4
- `original_location` must be non-empty string
- `local_storage_path` must be valid filesystem path
- `case_id` is NULL for draft sources; non-NULL for case-associated sources
- `status` transitions: draft → pending → (acquired|partial|failed)
- `content_type_acquired` must align with `source_type` capabilities
- `acquired_by` must reference valid investigator ID (external validation)
- **Pagination-specific (NEW)**:
  - If `source_type` = "paginated_webpage": `sequence_number` and `sequence_group_id` MUST be non-NULL
  - If `sequence_number` is non-NULL: `sequence_number` must be >= 1 (1-based indexing)
  - If `sequence_group_id` is non-NULL: links to other sources with same `sequence_group_id` (verifiable)
  - If `parent_source_id` is non-NULL: must reference another Source with same `sequence_group_id`
  - `metadata` for "paginated_webpage" type MUST be PaginationMetadata

**State Transitions**:
```
draft ──acquire──> pending ──success──> acquired
                      │                    ▲
                      │                    │
                      └─────fallback──────┘
                      │
                      └──failure──> failed
```

**Relationships**:
- Has many `Acquisition` records (one per attempt)
- Has many `AccessLog` records (audit trail)
- Belongs to optional `Case` (external entity)

---

### Acquisition

**Purpose**: Represents a single acquisition attempt for a source

**Fields**:
```python
@dataclass
class Acquisition:
    acquisition_id: UUID                            # Unique identifier
    source_id: UUID                                 # Reference to source
    acquired_by: str                                # Investigator ID
    
    acquisition_method: Literal[                    # How acquired
        "youtube_transcript",
        "youtube_audio",
        "youtube_video",
        "image_download",
        "pdf_download",
        "ebook_download",
        "audio_file",
        "generic_download",
    ]
    
    timestamp: datetime                             # When attempted
    duration: Optional[float]                       # Time taken (seconds)
    
    status: Literal[                                # Outcome
        "success",
        "failed",
        "partial",
    ]
    
    error_message: Optional[str]                    # Specific reason if failed
    error_code: Optional[str]                       # Categorical error code
    
    file_size: Optional[int]                        # Bytes downloaded (if successful)
    file_checksum: Optional[str]                    # SHA-256 of downloaded content
```

**Validation Rules**:
- `acquisition_id` must be UUID v4
- `source_id` must reference existing Source
- `timestamp` must be <= current time
- `duration` must be positive if present
- `file_size` must be positive if present
- `error_message` required if status = "failed"

**Relationships**:
- Belongs to exactly one `Source`
- Ordered chronologically per source (multiple acquisitions for retry scenarios)

---

### SourceMetadata (Discriminated Union)

**Purpose**: Type-specific metadata for different source types

**VideoMetadata** (YouTube, video files):
```python
@dataclass
class VideoMetadata:
    title: Optional[str]
    uploader: Optional[str]
    duration: Optional[int]                        # Seconds
    upload_date: Optional[datetime]
    resolution: Optional[str]                      # e.g., "1920x1080"
    platform: str                                  # e.g., "youtube", "vimeo"
    
    transcript_available: bool
    transcript_language: Optional[str]              # e.g., "en", "es"
    transcript_source: Optional[                    # Where transcript comes from
        Literal["auto_generated", "manual"]
    ]
    
    audio_extractable: bool
    content_type_acquired: Literal[                 # What was actually acquired
        "transcript", "audio", "video"
    ]
```

**ImageMetadata** (photos, screenshots):
```python
@dataclass
class ImageMetadata:
    filename: str
    format: str                                    # e.g., "jpeg", "png", "webp"
    dimensions: tuple[int, int]                   # (width, height)
    date_captured: Optional[datetime]
    camera_info: Optional[str]                    # e.g., exif data
    
    text_extractable_ocr: bool                    # OCR capability detected?
    ocr_language: Optional[str]                   # Detected language for OCR
```

**DocumentMetadata** (PDF, documents):
```python
@dataclass
class DocumentMetadata:
    filename: str
    page_count: int
    file_size: int                                # Bytes
    format: str                                   # "pdf" typically
    
    text_extractable: bool                        # Native text extraction possible?
    text_extractable_ocr: bool                    # OCR possible for scanned text?
    extraction_method: Literal[                   # How to extract
        "native",                                 # Built-in PDF text
        "ocr",                                    # Requires OCR
        "none"                                    # No extraction possible
    ]
```

**AudioMetadata** (audio files, extracted audio):
```python
@dataclass
class AudioMetadata:
    filename: str
    duration: int                                 # Seconds
    format: str                                   # e.g., "mp3", "wav", "m4a"
    bitrate: Optional[int]                        # kbps
    sample_rate: Optional[int]                    # Hz
    
    source_type: Literal[                         # Origin
        "extracted_from_video",
        "native_audio_file"
    ]
    
    transcription_ready: bool                     # Ready for transcription service?
    suggested_transcription_method: Optional[str] # "automatic", "manual", etc.
```

**EbookMetadata** (e-books, ePub, Kindle):
```python
@dataclass
class EbookMetadata:
    title: str
    author: Optional[str]
    format: Literal["epub", "kindle", "pdf"]
    page_count: int
    
    text_extractable: bool
    chapters: Optional[List[str]]                 # Chapter titles if available
```

**GenericMetadata** (fallback for unknown types):
```python
@dataclass
class GenericMetadata:
    filename: str
    file_size: int
    format: Optional[str]
    custom_fields: dict[str, Any]                 # Investigator-provided
```

**PaginationMetadata** (paginated web resources - NEW):
```python
@dataclass
class PaginationMetadata:
    # Pagination Configuration
    url_pattern: str                              # Template with {{page_num}} placeholder
    start_page: int                               # First page number
    end_page: Optional[int]                       # Last page number (None = unknown)
    current_page: int                             # For individual page acquisitions
    total_pages_acquired: int                     # How many pages successfully acquired
    
    # Stop Conditions
    stop_condition: Optional[str]                 # "page_limit", "xpath_not_found", "regex_not_matched"
    stop_value: Optional[str]                     # e.g., page number limit or stopping text
    
    # Embedded Resources
    embedded_resources_count: int                 # Number of images/files extracted from page
    embedded_resource_types: list[str]            # Types found: ["image", "pdf", "text"]
    
    # Navigation
    next_page_xpath: Optional[str]                # XPath to find next page link
    next_page_regex: Optional[str]                # Regex pattern for next page URL
    
    # Metadata
    page_title: Optional[str]                     # HTML title of page
    page_content_hash: Optional[str]              # SHA-256 of page HTML content
    acquisition_attempts: int                     # Number of retry attempts for this page
```

---

### AcquisitionManifest

**Purpose**: Exportable catalogue of sources for documentation and downstream processing

**Fields**:
```python
@dataclass
class AcquisitionManifest:
    manifest_id: UUID
    created_timestamp: datetime
    created_by: str                               # Investigator ID
    
    case_id: Optional[str]                        # Case-specific or global?
    
    sources: List[Source]                         # All sources in manifest
    source_count: int                             # Summary count
    total_size_bytes: int                         # Sum of all files
    
    # Checksums for integrity
    manifest_checksum: str                        # SHA-256 of manifest JSON
```

**Export Format**: JSON Schema (see contracts/manifest-schema.json)

**Validation Rules**:
- `source_count` must equal length of `sources` array
- `total_size_bytes` must be sum of actual file sizes
- All sources must have `status = "acquired"`
- Manifest is immutable after creation

---

### AccessLog

**Purpose**: Audit trail for chain-of-custody compliance

**Fields**:
```python
@dataclass
class AccessLog:
    access_id: UUID
    source_id: UUID                               # What was accessed
    investigator_id: str                          # Who accessed
    
    access_action: Literal[                       # What was done
        "view",                                   # Metadata viewed
        "download",                               # Content downloaded
        "export",                                 # Included in manifest
    ]
    
    timestamp: datetime                           # When accessed
    case_id: Optional[str]                        # Case association at time of access
    ip_address_hash: str                          # Anonymized IP (SHA-256)
    
    user_agent: Optional[str]                     # If available
    additional_context: Optional[dict]            # For extension/debugging
```

**Validation Rules**:
- `access_id` must be UUID v4
- `source_id` must reference existing Source
- `investigator_id` must reference valid investigator
- `timestamp` must be <= current time
- Immutable after creation (append-only)

**Query Patterns** (indexes needed):
- By `source_id` (all access to specific source)
- By `investigator_id` (all access by specific investigator)
- By `timestamp` range (audit trail for time period)
- By `case_id` (all access within case)

---

## Core Validation Rules

### Access Control Validation

```python
def can_access_source(investigator: str, source: Source) -> bool:
    """Enforce case-scoped access control"""
    if source.is_draft:
        # Draft sources: only acquiring investigator can access
        return source.acquired_by == investigator
    else:
        # Case-associated: only investigators assigned to case
        case = get_case(source.case_id)
        return investigator in case.assigned_investigators or is_admin(investigator)
```

### Status Transition Validation

```python
def transition_status(source: Source, new_status: str) -> bool:
    """Validate only allowed state transitions"""
    valid_transitions = {
        "draft": {"pending"},
        "pending": {"acquired", "partial", "failed"},
        "acquired": set(),         # Terminal state
        "partial": set(),          # Terminal state
        "failed": {"pending"},     # Allow retry
    }
    return new_status in valid_transitions.get(source.status, set())
```

### Deduplication Validation

```python
def validate_not_duplicate(source: Source) -> bool:
    """Check for existing duplicate via adapter-specific logic"""
    adapter = get_adapter(source.source_type)
    dedup_sig = adapter.get_deduplication_signature(source)
    existing = query_sources_by_dedup_signature(dedup_sig)
    
    if existing:
        # Report potential duplicate with confidence level
        return False, existing.source_id, confidence_level
    return True, None, None
```

---

## Data Integrity Constraints

1. **Immutability**: Source records, Acquisition records, and AccessLog records are append-only
2. **Referential Integrity**: All `source_id` references must point to existing Source
3. **Case Association**: `case_id` must reference existing Case in case management system
4. **Audit Trail**: Every access logged with timestamp and investigator ID
5. **Checksum Verification**: File integrity verified on download using SHA-256

---

## Relationships & Foreign Keys

| From | To | Type | Constraint |
|------|----|----|-----------|
| Acquisition | Source | Many-to-One | CASCADE (delete all acquisitions with source) |
| AccessLog | Source | Many-to-One | CASCADE (delete all access logs with source) |
| Source | Case (external) | Many-to-One | Soft reference (case_id string) |
| AcquisitionManifest | Source | Many-to-Many | List reference (snapshot at time of export) |

---

## Cascade Acquisition State Machine

```
Source created (status=draft)
    │
    ├─ Investigator assigns to case
    │  → case_id set, status=draft
    │
    └─ Investigator initiates acquisition
       → status=pending, created Acquisition record
       │
       ├─ Adapter.cascade_acquire():
       │  1. Attempt transcript (if applicable)
       │     ├─ Success → file_size set, status=acquired, content_type="transcript"
       │     └─ Fail → proceed to audio
       │
       │  2. Attempt audio extraction (if applicable)
       │     ├─ Success → file_size set, status=acquired, content_type="audio"
       │     └─ Fail → proceed to video
       │
       │  3. Attempt video/media download
       │     ├─ Success → file_size set, status=acquired, content_type="video"
       │     └─ Fail → error_message set, status=failed
       │
       └─ Retry logic (exponential backoff):
          ├─ Attempt 1 (delay=1s)
          ├─ Attempt 2 (delay=5s)
          ├─ Attempt 3 (delay=30s)
          └─ Max retries → status=failed, specific error_code set
```

---

## Implementation Notes

- All entities use UUID v4 for primary keys (no sequential IDs for privacy)
- Timestamps use ISO 8601 format (UTC)
- Immutable record design enables temporal queries and audit compliance
- Soft references to external entities (case, investigator) reduce coupling
- Discriminated metadata union allows type-specific validation without base class pollution
- Access control enforced at service layer, not data layer
